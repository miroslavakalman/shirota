import glob
import pandas as pd

df = pd.concat([pd.read_parquet(f) for f in glob.glob("data/processed/*.parquet")])
print(df.groupby("location").agg(
    rows=("P", "size"),
    nan=("P", lambda s: s.isna().sum()),
    pv_kwh_per_kwp_year=("P", lambda s: s.sum() / 1000 / 6),
    wind_capacity_factor=("WIND_KW", lambda s: s.mean() / 2500),
    mean_ws_hub=("WS_HUB", "mean"),
).round(2))