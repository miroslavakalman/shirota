"""Скачивает данные для всех точек: погода NASA POWER + цель PVGIS из ОДНОЙ базы (PVGIS-ERA5).
Результат: data/era5/<точка>.parquet. Можно прерывать и запускать заново: готовые точки пропускаются.
Для южных точек погода берётся из уже скачанных файлов (data/processed), а PVGIS качается заново из ERA5."""
import os
import time

import pandas as pd

from src.data_loader import PARAMS, fetch_nasa_power_years, fetch_pvgis
from src.locations import ALL, ZONE
from src.wind import air_density, power_curve_kw, wind_at_hub

OUT = "data/era5"
os.makedirs(OUT, exist_ok=True)


def retry(fn, tries=3, pause=20):
    for i in range(tries):
        try:
            return fn()
        except Exception as e:
            print(f"   попытка {i + 1} не удалась: {e}")
            if i < tries - 1:
                time.sleep(pause)
    raise RuntimeError("все попытки исчерпаны")


done, failed = [], []
for name, (lat, lon) in ALL.items():
    path = f"{OUT}/{name}.parquet"
    if os.path.exists(path):
        print(f"{name}: уже есть, пропускаю")
        continue
    try:
        print(f"=== {name} ({ZONE[name]}) ===")
        old_path = f"data/processed/{name}.parquet"
        old = pd.read_parquet(old_path) if os.path.exists(old_path) else None
        nasa = old[PARAMS] if old is not None else retry(lambda: fetch_nasa_power_years(lat, lon, range(2018, 2024)))
        pv = retry(lambda: fetch_pvgis(lat, lon, 2018, 2023, db="PVGIS-ERA5"))
        df = nasa.join(pv, how="inner")

        n_nan = int(df.isna().sum().sum())
        if n_nan:
            print(f"   пропусков: {n_nan}, заполняю интерполяцией")
            df = df.interpolate(limit=6).ffill().bfill()

        df["WS_HUB"] = wind_at_hub(df["WS10M"].values, df["WS50M"].values)
        df["RHO"] = air_density(df["T2M"].values, df["PS"].values)
        df["WIND_KW"] = power_curve_kw(df["WS_HUB"].values, df["RHO"].values)
        df["location"], df["zone"], df["lat"], df["lon"] = name, ZONE[name], lat, lon
        df["db"] = "PVGIS-ERA5"
        df.to_parquet(path)

        msg = f"{name}: сохранено {len(df)} строк, PV {df['P'].sum() / 6 / 1000:.0f} кВт·ч/кВт·год"
        if old is not None:
            msg += f" (SARAH было {old['P'].sum() / 6 / 1000:.0f})"
        print(msg)
        if len(df) != 52584:
            print(f"   ВНИМАНИЕ: ожидалось 52584 строк")
        done.append(name)
    except Exception as e:
        print(f"{name}: ОШИБКА -> {e}")
        failed.append(name)

print(f"\nГотово: {len(done)}, ошибки: {failed or 'нет'}")