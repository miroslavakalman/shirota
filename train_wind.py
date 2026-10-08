import glob
import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures, StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

RATED = 2500
df = pd.concat([pd.read_parquet(f) for f in glob.glob("data/processed/*.parquet")])
df["WS_HUB3"] = df["WS_HUB"] ** 3
df["WS10_x_WS50"] = df["WS10M"] * df["WS50M"]

train = df[df.index.year <= 2021]
test = df[df.index.year == 2023]
y_tr, y_te = train["WIND_KW"], test["WIND_KW"]


def report(name, y_true, y_pred):
    y_pred = np.clip(y_pred, 0, RATED)
    mae = mean_absolute_error(y_true, y_pred)
    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    r2 = r2_score(y_true, y_pred)
    print(f"{name:34s} MAE={mae:6.1f} kW  RMSE={rmse:6.1f} kW  "
          f"R2={r2:.3f}  nMAE={mae / RATED * 100:.1f}%")


# 1. Linear on hub speed only
f1 = ["WS_HUB"]
m1 = LinearRegression().fit(train[f1], y_tr)
report("Linear: WS_HUB", y_te, m1.predict(test[f1]))

# 2. Linear with v^3 and density
f2 = ["WS_HUB", "WS_HUB3", "RHO"]
m2 = LinearRegression().fit(train[f2], y_tr)
report("Linear: WS_HUB, WS_HUB^3, RHO", y_te, m2.predict(test[f2]))

# 3. Polynomial regression (degree 3) on raw NASA inputs
f3 = ["WS10M", "WS50M", "T2M", "PS"]
m3 = make_pipeline(StandardScaler(), PolynomialFeatures(3), LinearRegression())
m3.fit(train[f3], y_tr)
report("Polynomial deg 3: raw NASA", y_te, m3.predict(test[f3]))

# 4. Gradient boosting on raw NASA inputs (no engineered features)
m4 = HistGradientBoostingRegressor(max_iter=300, random_state=42)
m4.fit(train[f3], y_tr)
report("Gradient boosting: raw NASA", y_te, m4.predict(test[f3]))

# 5. Gradient boosting with engineered features
f5 = ["WS10M", "WS50M", "WS_HUB", "WS_HUB3", "RHO", "T2M", "PS"]
m5 = HistGradientBoostingRegressor(max_iter=300, random_state=42)
m5.fit(train[f5], y_tr)
report("Gradient boosting: engineered", y_te, m5.predict(test[f5]))

joblib.dump(m4, "data/wind_gb.joblib")
joblib.dump(m1, "data/wind_lin.joblib")