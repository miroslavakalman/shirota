import numpy as np
import pandas as pd
import pvlib

SOLAR_FEATURES = [
    "ALLSKY_SFC_SW_DWN", "CLRSKY_SFC_SW_DWN", "kt", "T2M", "WS10M",
    "cos_zen", "hour_sin", "hour_cos", "doy_sin", "doy_cos",
]


def build_solar_features(df, lat, lon):
    """df: NASA POWER hourly DataFrame with a naive UTC DatetimeIndex."""
    df = df.copy()
    idx = df.index
    df["hour_sin"] = np.sin(2 * np.pi * idx.hour / 24)
    df["hour_cos"] = np.cos(2 * np.pi * idx.hour / 24)
    df["doy_sin"] = np.sin(2 * np.pi * idx.dayofyear / 365.25)
    df["doy_cos"] = np.cos(2 * np.pi * idx.dayofyear / 365.25)

    sp = pvlib.solarposition.get_solarposition(idx.tz_localize("UTC"), lat, lon)
    df["cos_zen"] = np.clip(np.cos(np.radians(sp["apparent_zenith"].values)), 0, None)

    # clear-sky index: how cloudy it is (0 = fully overcast, ~1 = clear)
    clr = df["CLRSKY_SFC_SW_DWN"]
    df["kt"] = np.where(clr > 10, df["ALLSKY_SFC_SW_DWN"] / clr, 0.0)
    return df