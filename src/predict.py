import json
import os
from datetime import datetime
from functools import lru_cache
from zoneinfo import ZoneInfo

import joblib
import numpy as np
import pandas as pd
from timezonefinder import TimezoneFinder

from src.features import SOLAR_FEATURES, build_solar_features
from src.weather import NASA_COLS, SITES, YEARS, WeatherUnavailable, get_weather  # noqa: F401 (реэкспорт)
from src.wind import RATED_KW, air_density, power_curve_kw, wind_at_hub

WINDOW = 3                                  # +/- days around the target day
BBOX = (41.0, 70.0, 19.0, 180.0)            # lat_min, lat_max, lon_min, lon_max (Россия без Чукотки восточнее 180°)
HUB_100 = 100.0


# ---- solar model: v2 (28 точек, ERA5) если есть, иначе старая ----
def _load_solar():
    v2 = "data/solar_gb_v2.joblib"
    if os.path.exists(v2):
        feats = list(SOLAR_FEATURES)
        meta = v2.replace(".joblib", ".json")
        if os.path.exists(meta):
            with open(meta, encoding="utf-8") as fh:
                feats = json.load(fh)["features"]
        return joblib.load(v2), feats
    print("ВНИМАНИЕ: data/solar_gb_v2.joblib не найден, используется старая модель, обученная только на юге.")
    return joblib.load("data/solar_gb.joblib"), list(SOLAR_FEATURES)


SOLAR_MODEL, MODEL_FEATURES = _load_solar()


def in_region(lat, lon):
    return BBOX[0] <= lat <= BBOX[1] and BBOX[2] <= lon <= BBOX[3]


# ---- часовой пояс точки (в России с 2014 года нет перехода на летнее время) ----
_tf = TimezoneFinder()


@lru_cache(maxsize=1024)
def _offset(lat, lon):
    tz = _tf.timezone_at(lat=lat, lng=lon)
    if tz:
        try:
            return int(ZoneInfo(tz).utcoffset(datetime(2023, 6, 1)).total_seconds() // 3600)
        except Exception:
            pass
    return int(round(lon / 15))


def utc_offset(lat, lon):
    return _offset(round(lat, 1), round(lon, 1))


# ---- выработка на 1 кВт ----
def solar_unit(df, lat, lon):
    """Доля номинала (0..1) для солнечной станции по часам. df: погода NASA, индекс UTC."""
    feats = build_solar_features(df, lat, lon)
    feats["lat"] = lat                       # используется, только если модель обучена с широтой
    raw = SOLAR_MODEL.predict(feats[MODEL_FEATURES])
    return np.clip(raw, 0, 1000) / 1000      # PVGIS P is W per 1 kWp


def wind_unit(ws10, ws50, t, p, hub=HUB_100):
    """Доля номинала ветрогенератора по физике: профиль ветра + кривая мощности + плотность воздуха."""
    ws = wind_at_hub(np.asarray(ws10, dtype=float), np.asarray(ws50, dtype=float), hub)
    rho = air_density(np.asarray(t, dtype=float), np.asarray(p, dtype=float))
    return power_curve_kw(ws, rho) / RATED_KW


def _weather_samples(lat, lon, date):
    """Returns (weather array (n,24,vars), UTC timestamps array (n,24)) for historical analog days."""
    df = get_weather(lat, lon)[NASA_COLS]
    out, times = [], []
    for y in YEARS:
        try:
            base = pd.Timestamp(year=y, month=date.month, day=date.day)
        except ValueError:                       # Feb 29 in a non-leap year
            base = pd.Timestamp(year=y, month=2, day=28)
        for k in range(-WINDOW, WINDOW + 1):
            # Берем календарный день в UTC, без сдвига на часовой пояс точки.
            # Модель обучалась на UTC, значит и на входе должен быть UTC.
            start = base + pd.Timedelta(days=k)
            idx = pd.date_range(start, periods=24, freq="h")
            arr = df.reindex(idx).to_numpy()
            if np.isnan(arr).any():              # edges of the data range
                continue
            out.append(arr)
            times.append(idx.values)
    return np.stack(out), np.stack(times)


def predict_day(lat, lon, date, kind, capacity_kw=None):
    off = utc_offset(lat, lon)
    S, T = _weather_samples(lat, lon, date)
    n = S.shape[0]
    flat = pd.DataFrame(S.reshape(-1, len(NASA_COLS)), columns=NASA_COLS)
    
    if kind == "solar":
        # Каждая из n*24 строк получает своё реальное UTC-время
        flat.index = pd.DatetimeIndex(T.reshape(-1))
        per_unit = solar_unit(flat, lat, lon)
        capacity_kw = capacity_kw or 1.0                  # kWp
    else:
        per_unit = wind_unit(flat["WS10M"], flat["WS50M"], flat["T2M"], flat["PS"], HUB_100)
        capacity_kw = capacity_kw or float(RATED_KW)      # one 2.5 MW turbine

    kw = per_unit.reshape(n, 24) * capacity_kw            # kW per hour, per sample (UTC)
    daily = kw.sum(axis=1)                                # kWh per sample day (UTC)

    # Сдвиг в местное время только для отображения.
    # off часов: например, UTC+8 означает, что местное время = UTC + 8.
    # Чтобы перевести график из UTC в местное время, нужно "прокрутить" массив влево на off.
    kw_local = np.roll(kw, -off, axis=1)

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
             "kw": round(float(kw_local[:, h].mean()), 3),
             "p10": round(float(np.percentile(kw_local[:, h], 10)), 3),
             "p90": round(float(np.percentile(kw_local[:, h], 90)), 3)}
            for h in range(24)
        ],
    }