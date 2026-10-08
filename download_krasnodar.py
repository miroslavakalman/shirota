import os
from src.data_loader import fetch_nasa_power_years, fetch_pvgis

os.makedirs("data/processed", exist_ok=True)

nasa = fetch_nasa_power_years(45.04, 38.98, range(2018, 2024))   # Krasnodar
pv = fetch_pvgis(45.04, 38.98, 2018, 2023)
df = nasa.join(pv, how="inner")
df.to_parquet("data/processed/krasnodar.parquet")
print(df.describe())