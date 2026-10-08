import os
import pandas as pd
from src.locations import LOCATIONS
from src.data_loader import fetch_nasa_power_years, fetch_pvgis
from src.wind import wind_at_hub, air_density, power_curve_kw

os.makedirs("data/processed", exist_ok=True)
YEARS = range(2018, 2024)

for name, (lat, lon) in LOCATIONS.items():
    path = f"data/processed/{name}.parquet"
    if os.path.exists(path):
        print(f"{name}: already downloaded, skipping")
        continue
    try:
        print(f"=== {name} ===")
        nasa = fetch_nasa_power_years(lat, lon, YEARS)
        pv = fetch_pvgis(lat, lon, 2018, 2023)
        df = nasa.join(pv, how="inner")

        # wind target
        df["WS_HUB"] = wind_at_hub(df["WS10M"].values, df["WS50M"].values)
        df["RHO"] = air_density(df["T2M"].values, df["PS"].values)
        df["WIND_KW"] = power_curve_kw(df["WS_HUB"].values, df["RHO"].values)

        df["location"] = name
        df["lat"], df["lon"] = lat, lon
        df.to_parquet(path)
        print(f"{name}: saved {len(df)} rows")
    except Exception as e:
        print(f"{name}: FAILED -> {e}")