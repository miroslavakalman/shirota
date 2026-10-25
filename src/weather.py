"""Погода NASA POWER для любой точки.
1) если рядом (< NEAR_SITE_KM) есть один из 28 городов проекта, берутся готовые данные из data/era5;
2) иначе погода за 2018-2023 загружается из NASA (по годам, параллельно) и кэшируется в data/cache,
   так что повторные запросы к той же точке мгновенные."""
import glob
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from src.data_loader import fetch_nasa_power

NASA_COLS = ["ALLSKY_SFC_SW_DWN", "CLRSKY_SFC_SW_DWN", "T2M", "WS10M", "WS50M", "PS"]
YEARS = range(2018, 2024)
CACHE_DIR = "data/cache"
STEP = 0.25            # шаг сетки кэша, градусы (мельче родной сетки NASA, поэтому точность не теряется)
NEAR_SITE_KM = 25
WORKERS = 3            # параллельных запросов к NASA; при ошибках 429 уменьшите до 1-2
MSG = "Не удалось получить погоду NASA POWER для этой точки. Проверьте интернет и повторите через минуту."


class WeatherUnavailable(Exception):
    pass


def _km(lat1, lon1, lat2, lon2):
    p = np.pi / 180
    a = (np.sin((lat2 - lat1) * p / 2) ** 2
         + np.cos(lat1 * p) * np.cos(lat2 * p) * np.sin((lon2 - lon1) * p / 2) ** 2)
    return float(12742 * np.arcsin(np.sqrt(a)))


def _load_sites():
    folder = "data/era5" if glob.glob("data/era5/*.parquet") else "data/processed"
    out = {}
    for f in sorted(glob.glob(f"{folder}/*.parquet")):
        d = pd.read_parquet(f, columns=NASA_COLS + ["location", "lat", "lon"])
        out[d["location"].iloc[0]] = {"lat": float(d["lat"].iloc[0]), "lon": float(d["lon"].iloc[0]),
                                      "df": d[NASA_COLS]}
    return out


SITES = _load_sites()
_locks, _guard = {}, threading.Lock()


def _download(lat, lon):
    def one(year):
        last = None
        for i in range(3):
            try:
                return fetch_nasa_power(lat, lon, f"{year}0101", f"{year}1231")
            except Exception as e:                      # сеть, 429, 5xx
                last = e
                if i < 2:
                    time.sleep(2 * (i + 1))
        raise WeatherUnavailable(MSG) from last

    try:
        with ThreadPoolExecutor(max_workers=WORKERS) as ex:
            parts = list(ex.map(one, YEARS))
        df = pd.concat(parts).sort_index()[NASA_COLS]
        df = df[~df.index.duplicated()]
        full = pd.date_range("2018-01-01", "2023-12-31 23:00", freq="h")
        df = df.reindex(full)
        if df.isna().any(axis=1).mean() > 0.05:
            raise WeatherUnavailable("NASA POWER не вернул данных для этой точки.")
        df = df.interpolate(limit=6).ffill().bfill()
        if df.isna().any().any():
            raise WeatherUnavailable("NASA POWER не вернул данных для этой точки.")
        return df
    except WeatherUnavailable:
        raise
    except Exception as e:
        raise WeatherUnavailable(MSG) from e


def get_weather(lat, lon):
    """Почасовая погода 2018-2023 (UTC, колонки NASA_COLS) для точки."""
    if SITES:
        name, s = min(SITES.items(), key=lambda kv: _km(lat, lon, kv[1]["lat"], kv[1]["lon"]))
        if _km(lat, lon, s["lat"], s["lon"]) < NEAR_SITE_KM:
            return s["df"]
    la, lo = round(lat / STEP) * STEP, round(lon / STEP) * STEP
    key = f"{la:.2f}_{lo:.2f}"
    path = os.path.join(CACHE_DIR, f"nasa_{key}.parquet")
    with _guard:
        lock = _locks.setdefault(key, threading.Lock())
    with lock:                                          # одновременные запросы к одной точке качают один раз
        if os.path.exists(path):
            try:
                return pd.read_parquet(path)[NASA_COLS]
            except Exception:
                pass                                    # битый файл кэша: перекачаем
        df = _download(la, lo)
        os.makedirs(CACHE_DIR, exist_ok=True)
        tmp = path + ".tmp"
        df.to_parquet(tmp)
        os.replace(tmp, path)
        return df