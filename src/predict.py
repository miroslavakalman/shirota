import glob
import joblib
import numpy as np
import pandas as pd
from src.features import build_solar_features, SOLAR_FEATURES

NASA_COLS = ["ALLSKY_SFC_SW_DWN", "CLRSKY_SFC_SW_DWN", "T2M", "WS10M", "WS50M", "PS"]
WIND_F = ["WS10M", "WS50M", "T2M", "PS"]
YEARS = range(2018, 2024)
WINDOW = 3                                  # +/- days around the target day
BBOX = (43.0, 50.0, 33.0, 50.0)             # lat_min, lat_max, lon_min, lon_max

# ---- load data and models once at startup ----
SITES = {}
for f in glob.glob("data/processed/*.parquet"):
    d = pd.read_parquet(f)
    SITES[d["location"].iloc[0]] = {
        "lat": float(d["lat"].iloc[0]),
        "lon": float(d["lon"].iloc[0]),
        "df": d[NASA_COLS],
    }
SOLAR_MODEL = joblib.load("data/solar_gb.joblib")
WIND_MODEL = joblib.load("data/wind_gb.joblib")


def in_region(lat, lon):
    return BBOX[0] <= lat <= BBOX[1] and BBOX[2] <= lon <= BBOX[3]


def utc_offset(lon):
    """Moscow time (UTC+3) for most of the region, UTC+4 for Astrakhan."""
    return 4 if lon >= 46.5 else 3


def _km(lat1, lon1, lat2, lon2):
    p = np.pi / 180
    a = (np.sin((lat2 - lat1) * p / 2) ** 2
         + np.cos(lat1 * p) * np.cos(lat2 * p) * np.sin((lon2 - lon1) * p / 2) ** 2)
    return 12742 * np.arcsin(np.sqrt(a))


def _weights(lat, lon, k=3):
    items = sorted(((n, _km(lat, lon, s["lat"], s["lon"])) for n, s in SITES.items()),
                   key=lambda x: x[1])[:k]
    if items[0][1] < 1:
        return {items[0][0]: 1.0}
    w = {n: 1 / d ** 2 for n, d in items}
    total = sum(w.values())
    return {n: v / total for n, v in w.items()}


def _weather_samples(lat, lon, date, off):
    """Returns array (n_samples, 24, n_vars): historical weather for the
    same local day, blended between the nearest sites."""
    w = _weights(lat, lon)
    out = []
    for y in YEARS:
        try:
            base = pd.Timestamp(year=y, month=date.month, day=date.day)
        except ValueError:                       # Feb 29 in a non-leap year
            base = pd.Timestamp(year=y, month=2, day=28)
        for k in range(-WINDOW, WINDOW + 1):
            start = base + pd.Timedelta(days=k) - pd.Timedelta(hours=off)
            idx = pd.date_range(start, periods=24, freq="h")
            blended = sum(wt * SITES[n]["df"].reindex(idx).to_numpy()
                          for n, wt in w.items())
            if np.isnan(blended).any():          # edges of the data range
                continue
            out.append(blended)
    return np.stack(out)


def predict_day(lat, lon, date, kind, capacity_kw=None):
    off = utc_offset(lon)
    S = _weather_samples(lat, lon, date, off)
    n = S.shape[0]
    flat = pd.DataFrame(S.reshape(-1, len(NASA_COLS)), columns=NASA_COLS)

    if kind == "solar":
        times = pd.date_range(pd.Timestamp(date) - pd.Timedelta(hours=off),
                              periods=24, freq="h")
        flat.index = pd.DatetimeIndex(np.tile(times.values, n))
        feats = build_solar_features(flat, lat, lon)
        raw = SOLAR_MODEL.predict(feats[SOLAR_FEATURES])
        per_unit = np.clip(raw, 0, 1000) / 1000          # PVGIS P is W per 1 kWp
        capacity_kw = capacity_kw or 1.0                  # kWp
    else:
        raw = WIND_MODEL.predict(flat[WIND_F])
        per_unit = np.clip(raw, 0, 2500) / 2500
        capacity_kw = capacity_kw or 2500.0               # one 2.5 MW turbine

    kw = per_unit.reshape(n, 24) * capacity_kw            # kW per hour, per sample
    daily = kw.sum(axis=1)                                # kWh per sample day

    return {
        "type": kind,
        "date": str(date),
        "lat": lat, "lon": lon,
        "capacity_kw": capacity_kw,
        "utc_offset": off,
        "n_samples": int(n),
        "method": "climatological analog ensemble (2018-2023)",
        "daily_kwh": round(float(daily.mean()), 2),
        "daily_kwh_p10": round(float(np.percentile(daily, 10)), 2),
        "daily_kwh_p90": round(float(np.percentile(daily, 90)), 2),
        "hourly": [
            {"hour": h,
             "kw": round(float(kw[:, h].mean()), 3),
             "p10": round(float(np.percentile(kw[:, h], 10)), 3),
             "p90": round(float(np.percentile(kw[:, h], 90)), 3)}
            for h in range(24)
        ],
    }