import glob
import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from src.features import build_solar_features, SOLAR_FEATURES

# ---- load and build features per location ----
parts = []
for f in glob.glob("data/processed/*.parquet"):
    d = pd.read_parquet(f)
    lat, lon = d["lat"].iloc[0], d["lon"].iloc[0]
    parts.append(build_solar_features(d, lat, lon))
df = pd.concat(parts)

# ---- split by TIME, not randomly ----
train = df[df.index.year <= 2021]
val = df[df.index.year == 2022]
test = df[df.index.year == 2023]
print(f"train {len(train)}, val {len(val)}, test {len(test)}")

X_tr, y_tr = train[SOLAR_FEATURES], train["P"]
X_te, y_te = test[SOLAR_FEATURES], test["P"]


def report(name, y_true, y_pred):
    mae = mean_absolute_error(y_true, y_pred)
    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    r2 = r2_score(y_true, y_pred)
    nmae = mae / 1000 * 100          # % of the 1 kWp (1000 W) system size
    print(f"{name:22s} MAE={mae:6.1f} W  RMSE={rmse:6.1f} W  R2={r2:.3f}  nMAE={nmae:.1f}%")


# ---- baseline: climatology (mean P per location, month, hour in train) ----
clim = (train.groupby(["location", train.index.month, train.index.hour])["P"]
        .mean().rename("clim"))
keys = pd.MultiIndex.from_arrays([test["location"], test.index.month, test.index.hour])
report("Climatology baseline", y_te, clim.reindex(keys).values)

# ---- model 1: linear regression ----
lin = LinearRegression().fit(X_tr, y_tr)
report("Linear regression", y_te, lin.predict(X_te))

# ---- model 2: gradient boosting ----
gb = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.1, random_state=42)
gb.fit(X_tr, y_tr)
report("Gradient boosting", y_te, gb.predict(X_te))

# ---- linear coefficients (useful for the report) ----
print("\nLinear coefficients:")
for n, c in zip(SOLAR_FEATURES, lin.coef_):
    print(f"  {n:20s} {c:10.3f}")

joblib.dump(gb, "data/solar_gb.joblib")
joblib.dump(lin, "data/solar_lin.joblib")