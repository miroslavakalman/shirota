import requests
import numpy as np
import pandas as pd

NASA_URL = "https://power.larc.nasa.gov/api/temporal/hourly/point"
PARAMS = ["ALLSKY_SFC_SW_DWN", "CLRSKY_SFC_SW_DWN", "T2M",
          "WS10M", "WS50M", "RH2M", "PS"]


def fetch_nasa_power(lat, lon, start, end):
    """start/end as 'YYYYMMDD'. Returns a DataFrame indexed by UTC time."""
    r = requests.get(NASA_URL, params={
        "parameters": ",".join(PARAMS),
        "community": "RE",
        "latitude": lat, "longitude": lon,
        "start": start, "end": end,
        "format": "JSON", "time-standard": "UTC",
    }, timeout=120)
    r.raise_for_status()
    data = r.json()["properties"]["parameter"]
    df = pd.DataFrame(data)
    df.index = pd.to_datetime(df.index, format="%Y%m%d%H")
    df = df.astype(float).replace(-999.0, np.nan)   # -999 = missing value
    return df


def fetch_nasa_power_years(lat, lon, years):
    """Hourly requests are safer one year at a time."""
    parts = []
    for y in years:
        print(f"NASA POWER: downloading {y}...")
        parts.append(fetch_nasa_power(lat, lon, f"{y}0101", f"{y}1231"))
    return pd.concat(parts)


PVGIS_URL = "https://re.jrc.ec.europa.eu/api/v5_3/seriescalc"


def fetch_pvgis(lat, lon, startyear, endyear, tilt=None, aspect=0, db=None):
    params = {
        "lat": lat, "lon": lon,
        "startyear": startyear, "endyear": endyear,
        "pvcalculation": 1, "peakpower": 1, "loss": 14,
        "outputformat": "json",
    }
    if tilt is None:
        params["optimalinclination"] = 1   # let PVGIS choose the tilt
    else:
        params["angle"], params["aspect"] = tilt, aspect
    if db:
        params["raddatabase"] = db         # e.g. "PVGIS-SARAH3" or "PVGIS-ERA5"
    print("PVGIS: downloading...")
    r = requests.get(PVGIS_URL, params=params, timeout=300)
    r.raise_for_status()
    df = pd.DataFrame(r.json()["outputs"]["hourly"])
    df["time"] = pd.to_datetime(df["time"], format="%Y%m%d:%H%M").dt.floor("h")
    return df.set_index("time")[["P", "G(i)", "T2m", "WS10m"]]