import numpy as np
import pandas as pd
import pvlib

SOLAR_FEATURES = [
    "ALLSKY_SFC_SW_DWN", "CLRSKY_SFC_SW_DWN", "kt", "dni_norm", 
    "irr_tilt_approx",  # <-- НОВЫЙ ПРИЗНАК
    "T2M", "WS10M",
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
    allsky = df["ALLSKY_SFC_SW_DWN"]

    # kt имеет смысл только когда есть заметная ясная радиация и солнце не ниже горизонта.
    # Иначе kt = шум, и модель может "увидеть ясность" в сумерках.
    sun_up = df["cos_zen"] > 0.1
    meaningful = sun_up & (clr > 50)
    df["kt"] = np.where(meaningful, allsky / clr, 0.0)

    # Полезный дополнительный признак: нормализованная радиация (приближение DNI)
    # Устойчив на рассвете/закате, где cos_zen мал.
    df["dni_norm"] = np.where(sun_up, allsky / np.maximum(df["cos_zen"], 0.1), 0.0)
    df["irr_tilt_approx"] = df["ALLSKY_SFC_SW_DWN"] * np.maximum(df["cos_zen"], 0.2)
    
    return df