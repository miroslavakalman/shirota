"""Помогает ли признак широты (lat)? Сравниваем набор признаков base и base+lat
в двух постановках: B (обучение на всех зонах) и C (зона исключена из обучения).
Тест: 2023 год. Метрики: nMAE по дневным часам (cos_zen > 0), nMAE по всем часам
и смещение годовой выработки (bias, %), то есть то, что важно для калькулятора.
Запуск: python experiment_lat.py   (до 10-15 минут). Результат: data/lat_results.csv"""
import glob
import os

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from src.features import SOLAR_FEATURES, build_solar_features
from src.locations import ZONE

ITER = int(os.environ.get("MAX_ITER", "300"))
SETS = {"base": SOLAR_FEATURES, "lat": SOLAR_FEATURES + ["lat"]}

parts = []
for f in sorted(glob.glob("data/era5/*.parquet")):
    d = pd.read_parquet(f)
    parts.append(build_solar_features(d, d["lat"].iloc[0], d["lon"].iloc[0]))
df = pd.concat(parts)
df["zone"] = df["location"].map(ZONE)
train_all = df[df.index.year <= 2021]
test_all = df[df.index.year == 2023]


def fit(train, feats):
    return HistGradientBoostingRegressor(max_iter=ITER, random_state=42).fit(train[feats], train["P"])


def metrics(model, feats, test):
    p = np.clip(model.predict(test[feats]), 0, 1000)
    y = test["P"].to_numpy()
    err = np.abs(p - y)
    day = (test["cos_zen"] > 0).to_numpy()
    return {"nMAE_day%": err[day].mean() / 10, "nMAE_all%": err.mean() / 10,
            "bias%": (p.sum() - y.sum()) / y.sum() * 100}


rows = []
for set_name, feats in SETS.items():
    print(f"[{set_name}] B: все зоны...")
    mb = fit(train_all, feats)
    for zone in sorted(df["zone"].unique()):
        test = test_all[test_all["zone"] == zone]
        rows.append({"mode": "B", "zone": zone, "features": set_name, **metrics(mb, feats, test)})
        print(f"[{set_name}] C: без зоны {zone}...")
        mc = fit(train_all[train_all["zone"] != zone], feats)
        rows.append({"mode": "C", "zone": zone, "features": set_name, **metrics(mc, feats, test)})

res = pd.DataFrame(rows).round(2)
res.to_csv("data/lat_results.csv", index=False)
wide = res.pivot_table(index=["mode", "zone"], columns="features",
                       values=["nMAE_day%", "bias%"])
print("\n" + wide.to_string())
print("\nСохранено: data/lat_results.csv")
print("Смотрите прежде всего режим C: там проверяется, не мешает ли lat на незнакомом климате.")