"""Эксперимент: переносится ли модель на другой климат?
Одинаковый тестовый набор (2023 год каждой зоны) проверяется тремя моделями:
  A  обучена только на юге
  B  обучена на всех зонах (данные 2018-2021)
  C  обучена на всех зонах КРОМЕ проверяемой (незнакомый климат)
Метрики: nMAE (% от 1 кВт) и R2 для солнечной станции. Для ветра цель детерминирована, его не проверяем."""
import glob
import os

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score

from src.features import SOLAR_FEATURES, build_solar_features
from src.locations import ZONE

ITER = int(os.environ.get("MAX_ITER", "300"))

parts = []
for f in sorted(glob.glob("data/era5/*.parquet")):
    d = pd.read_parquet(f)
    parts.append(build_solar_features(d, d["lat"].iloc[0], d["lon"].iloc[0]))
df = pd.concat(parts)
df["zone"] = df["location"].map(ZONE)
print(f"точек: {df['location'].nunique()}, зон: {df['zone'].nunique()}, строк: {len(df)}")

train_all = df[df.index.year <= 2021]
test_all = df[df.index.year == 2023]


def fit(train):
    return HistGradientBoostingRegressor(max_iter=ITER, random_state=42).fit(train[SOLAR_FEATURES], train["P"])


def score(model, test):
    p = np.clip(model.predict(test[SOLAR_FEATURES]), 0, 1000)
    return r2_score(test["P"], p), mean_absolute_error(test["P"], p) / 10      # nMAE, %


print("A: обучаю на юге...")
model_a = fit(train_all[train_all["zone"] == "south"])
print("B: обучаю на всех зонах...")
model_b = fit(train_all)

rows = []
for zone in sorted(df["zone"].unique()):
    test = test_all[test_all["zone"] == zone]
    print(f"C: без зоны {zone}...")
    model_c = fit(train_all[train_all["zone"] != zone])
    (ra, ea), (rb, eb), (rc, ec) = score(model_a, test), score(model_b, test), score(model_c, test)
    rows.append({"zone": zone, "points": test["location"].nunique(),
                 "A_south_R2": ra, "A_nMAE%": ea, "B_all_R2": rb, "B_nMAE%": eb, "C_unseen_R2": rc, "C_nMAE%": ec})

res = pd.DataFrame(rows).round(3)
print("\n" + res.to_string(index=False))
res.to_csv("data/transfer_results.csv", index=False)
print("\nСохранено: data/transfer_results.csv")