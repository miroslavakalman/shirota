"""Итоговое обучение солнечной модели на всех 28 точках (цель: PVGIS-ERA5).
1) гиперпараметры выбираются по 2022 году (обучение 2018-2021);
2) честная оценка на 2023 годе (не использовался при выборе);
3) финальная модель переобучается на 2018-2023 и сохраняется.
Запуск:  python train_final.py          (базовые признаки)
         python train_final.py --lat    (с широтой; решайте по результатам experiment_lat.py)
Результат: data/solar_gb_v2.joblib и data/solar_gb_v2.json (признаки, параметры, метрики).
Старый data/solar_gb.joblib не трогается."""
import glob
import json
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from src.features import SOLAR_FEATURES, build_solar_features
from src.locations import ZONE

USE_LAT = "--lat" in sys.argv
FEATS = SOLAR_FEATURES + (["lat"] if USE_LAT else [])
GRID = [
    dict(max_iter=300, learning_rate=0.1),
    dict(max_iter=500, learning_rate=0.1, max_leaf_nodes=63),
    # Новые, более мощные конфигурации:
    dict(max_iter=800, learning_rate=0.05, max_leaf_nodes=127), 
    dict(max_iter=1000, learning_rate=0.05, max_leaf_nodes=255, l2_regularization=1.0),
]

parts = []
for f in sorted(glob.glob("data/era5/*.parquet")):
    d = pd.read_parquet(f)
    parts.append(build_solar_features(d, d["lat"].iloc[0], d["lon"].iloc[0]))
df = pd.concat(parts)
df["zone"] = df["location"].map(ZONE)
yr = df.index.year
train, val, test = df[yr <= 2021], df[yr == 2022], df[yr == 2023]
print(f"признаки: {FEATS}\ntrain {len(train)}, val {len(val)}, test {len(test)}")


def fit(data, params):
    model = HistGradientBoostingRegressor(random_state=42, **params)
    # Дневные часы весят больше — модель учится на них точнее,
    # не тратя ёмкость на ночные нули.
    weight = np.where(data["cos_zen"].to_numpy() > 0.0, 10.0, 1.0)
    return model.fit(data[FEATS], data["P"], sample_weight=weight)

def metrics(model, data):
    p = np.clip(model.predict(data[FEATS]), 0, 1000)
    y = data["P"].to_numpy()
    err = np.abs(p - y)
    day = (data["cos_zen"] > 0).to_numpy()
    ss_res, ss_tot = ((y - p) ** 2).sum(), ((y - y.mean()) ** 2).sum()
    return {"nMAE_day%": err[day].mean() / 10, "nMAE_all%": err.mean() / 10,
            "R2_all": 1 - ss_res / ss_tot, "bias%": (p.sum() - y.sum()) / y.sum() * 100}


best, best_err = None, 1e9
for params in GRID:
    m = metrics(fit(train, params), val)
    print(f"val 2022 {params}: nMAE_day={m['nMAE_day%']:.3f}%")
    if m["nMAE_day%"] < best_err:
        best, best_err = params, m["nMAE_day%"]
print(f"\nвыбрано: {best}")

model = fit(train, best)
overall = metrics(model, test)
print("\nТест 2023, все точки:", {k: round(v, 3) for k, v in overall.items()})
by_zone = {}
for zone, t in test.groupby("zone"):
    by_zone[zone] = {k: round(v, 3) for k, v in metrics(model, t).items()}
    print(f"  {zone:13s}", by_zone[zone])

final = fit(df, best)                      # финальная модель видит все годы
joblib.dump(final, "data/solar_gb_v2.joblib")
with open("data/solar_gb_v2.json", "w", encoding="utf-8") as fh:
    json.dump({"features": FEATS, "params": best, "target": "PVGIS-ERA5",
               "points": int(df["location"].nunique()),
               "test_2023": {k: round(v, 4) for k, v in overall.items()},
               "test_2023_by_zone": by_zone}, fh, ensure_ascii=False, indent=2)
print("\nСохранено: data/solar_gb_v2.joblib, data/solar_gb_v2.json")