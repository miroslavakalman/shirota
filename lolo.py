import glob
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from src.features import build_solar_features, SOLAR_FEATURES

# ---- load ----
parts = []
for f in glob.glob("data/processed/*.parquet"):
    d = pd.read_parquet(f)
    parts.append(build_solar_features(d, d["lat"].iloc[0], d["lon"].iloc[0]))
df = pd.concat(parts)

WIND_F = ["WS10M", "WS50M", "T2M", "PS"]
rows = []

for loc in sorted(df["location"].unique()):
    train = df[df["location"] != loc]
    test = df[df["location"] == loc]

    # solar
    ms = HistGradientBoostingRegressor(max_iter=300, random_state=42)
    ms.fit(train[SOLAR_FEATURES], train["P"])
    ps = np.clip(ms.predict(test[SOLAR_FEATURES]), 0, 1000)

    # wind
    mw = HistGradientBoostingRegressor(max_iter=300, random_state=42)
    mw.fit(train[WIND_F], train["WIND_KW"])
    pw = np.clip(mw.predict(test[WIND_F]), 0, 2500)

    rows.append({
        "location": loc,
        "solar_R2": r2_score(test["P"], ps),
        "solar_nMAE_%": mean_absolute_error(test["P"], ps) / 1000 * 100,
        "wind_R2": r2_score(test["WIND_KW"], pw),
        "wind_nMAE_%": mean_absolute_error(test["WIND_KW"], pw) / 2500 * 100,
    })
    print(f"{loc} done")

print(pd.DataFrame(rows).round(3).to_string(index=False))