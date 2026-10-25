"""Проверка скачанных данных: согласованность выработки PVGIS-ERA5 с радиацией NASA,
разброс по годам и поиск совпадающих рядов (например Симферополь и Новороссийск: 1416 и 1416).
Ничего не скачивает. Запуск: python check_era5.py"""
import glob

import numpy as np
import pandas as pd

from src.locations import ZONE

rows, series = [], {}
for f in sorted(glob.glob("data/era5/*.parquet")):
    d = pd.read_parquet(f)
    name = d["location"].iloc[0]
    pv_year = d["P"].groupby(d.index.year).sum() / 1000          # кВт·ч/кВт по годам
    ghi = d["ALLSKY_SFC_SW_DWN"].sum() / 6 / 1000                # кВт·ч/м² в год (среднее)
    pv = d["P"].sum() / 6 / 1000
    rows.append({
        "location": name, "zone": ZONE[name], "lat": d["lat"].iloc[0],
        "PV_kWh/kW": round(pv), "GHI_kWh/m2": round(ghi), "PV/GHI": round(pv / ghi, 2),
        "PV_min_year": round(pv_year.min()), "PV_max_year": round(pv_year.max()),
        "T2M_mean": round(d["T2M"].mean(), 1),
    })
    series[name] = d["P"].to_numpy()

res = pd.DataFrame(rows).sort_values("PV/GHI")
print(res.to_string(index=False))
print("\nКак читать: PV/GHI растёт к северу (наклон панелей даёт больше) и падает в жару.")
print("Точки, сильно выбивающиеся из соседей по широте, стоит проверить вручную.\n")

print("Совпадающие ряды выработки (доля одинаковых ненулевых часов > 20%):")
names, found = list(series), False
for i, a in enumerate(names):
    for b in names[i + 1:]:
        x, y = series[a], series[b]
        if len(x) != len(y):
            continue
        nz = (x > 0) & (y > 0)
        share = float((x[nz] == y[nz]).mean()) if nz.any() else 0.0
        if share > 0.2:
            print(f"  {a} / {b}: {share:.0%}")
            found = True
if not found:
    print("  нет, ряды разные (одинаковые годовые суммы случайны)")