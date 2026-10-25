"""Связка калькулятора с моделями проекта: погода -> выработка (регрессия) -> часовая симуляция -> экономика."""
from functools import lru_cache

import numpy as np
import pandas as pd

from src import engine as en
from src import predict as pr
from src.wind import RATED_KW, air_density, power_curve_kw, wind_at_hub

YEARS = list(pr.YEARS)


def _by_year(idx_local, arr):
    s = pd.Series(arr, index=idx_local)
    out = {}
    for y in YEARS:
        full = pd.date_range(f"{y}-01-01", f"{y}-12-31 23:00", freq="h")
        out[y] = s.reindex(full).ffill().bfill().to_numpy()
    return out


@lru_cache(maxsize=32)
def _series(lat, lon):
    """Часовые ряды 2018-2023 для точки (местное время): выработка PV на 1 кВт
    и сырые метеопараметры для расчёта ветра на нужной высоте."""
    off = pr.utc_offset(lat, lon)
    df = pr.get_weather(lat, lon)                       # NASA POWER для этой точки (кэш или загрузка)
    pv = pr.solar_unit(df, lat, lon)
    idx = df.index + pd.Timedelta(hours=off)
    cols = {"pv": pv, "ws10": df["WS10M"].to_numpy(), "ws50": df["WS50M"].to_numpy(),
            "t": df["T2M"].to_numpy(), "p": df["PS"].to_numpy()}
    return {k: _by_year(idx, v) for k, v in cols.items()}


def _wind_unit(S, y, hub):
    """Выработка ветрогенератора на 1 кВт номинала в долях от номинала (физический расчёт)."""
    ws = wind_at_hub(S["ws10"][y], S["ws50"][y], hub)
    return power_curve_kw(ws, air_density(S["t"][y], S["p"][y])) / RATED_KW


def _r(x, n=2):
    return None if x is None else round(float(x), n)


def run_calc(lat, lon, system, appliances, econ):
    lat_r, lon_r = round(lat * 20) / 20, round(lon * 20) / 20      # кэш по сетке ~5 км
    S = _series(lat_r, lon_r)

    load24, lstat = en.load_profile(appliances)
    kind = system["type"]
    grid = kind != "offgrid"
    batt = 0.0 if kind == "grid" else system["battery_kwh"]
    pv_kw, wind_kw, hub = system["pv_kw"], system["wind_kw"], system["wind_hub_m"]
    orient = en.ORIENT[system["orientation"]]
    export_ok = grid and (econ["sell_price"] or 0) > 0
    tar24 = en.tariff_24(econ)

    acc = {k: [] for k in ("gen", "pv", "wind", "load", "imp", "exp", "unm", "cur", "sav")}
    monthly = {k: np.zeros(12) for k in ("pv", "wind", "load", "imp", "exp")}
    series = {k: [] for k in ("pv", "wind", "load", "imp", "soc", "mon", "hod")}
    pv_yield_day = []

    for y in YEARS:
        n = len(S["pv"][y])
        days = n // 24
        mon = pd.date_range(f"{y}-01-01", periods=n, freq="h").month.to_numpy()
        pv = S["pv"][y] * pv_kw * orient
        wd = _wind_unit(S, y, hub) * wind_kw if wind_kw > 0 else np.zeros(n)
        load = np.tile(load24, days)
        imp, exp, unm, cur, soc = en.dispatch(pv + wd, load, batt, grid, export_ok)
        tar = np.tile(tar24, days)
        served = load - imp - unm                                   # покрыто собственной генерацией
        sav = float((served * tar).sum() + exp.sum() * (econ["sell_price"] or 0))
        for k, v in (("gen", (pv + wd).sum()), ("pv", pv.sum()), ("wind", wd.sum()), ("load", load.sum()),
                     ("imp", imp.sum()), ("exp", exp.sum()), ("unm", unm.sum()), ("cur", cur.sum()), ("sav", sav)):
            acc[k].append(float(v))
        for k, a in (("pv", pv), ("wind", wd), ("load", load), ("imp", imp), ("exp", exp)):
            monthly[k] += np.bincount(mon, weights=a, minlength=13)[1:]
        for k, a in (("pv", pv), ("wind", wd), ("load", load), ("imp", imp), ("soc", soc), ("mon", mon),
                     ("hod", np.tile(np.arange(24), days))):
            series[k].append(a)
        pv_yield_day.append(S["pv"][y].sum() * orient / days)

    m = lambda k: float(np.mean(acc[k]))
    ny = len(YEARS)
    monthly = {k: (v / ny).round(1).tolist() for k, v in monthly.items()}
    cat = {k: np.concatenate(v) for k, v in series.items()}

    def typical(month):
        mask = cat["mon"] == month
        cnt = np.bincount(cat["hod"][mask], minlength=24)
        return {k: (np.bincount(cat["hod"][mask], weights=cat[k][mask], minlength=24) / cnt).round(3).tolist()
                for k in ("pv", "wind", "load", "imp", "soc")}

    capex = econ["capex_total"] if econ["capex_total"] else (
        pv_kw * econ["capex_pv_per_kw"] + wind_kw * econ["capex_wind_per_kw"] + batt * econ["capex_battery_per_kwh"])
    eco = en.economics(acc["sav"], m("gen"), capex, batt * econ["capex_battery_per_kwh"], econ)

    load_y, gen_y = m("load"), m("gen")
    unserved = m("imp") + m("unm")
    yield_kwp = float(np.mean(pv_yield_day))                        # кВт·ч/кВт·сутки
    return {
        "location": {"lat": lat, "lon": lon, "utc_offset": pr.utc_offset(lat, lon)},
        "load": {**{k: _r(v) for k, v in lstat.items()},
                 "monthly_kwh": _r(lstat["daily_kwh"] * 30.4, 1)},
        "generation": {
            "annual_kwh": _r(gen_y, 0), "pv_annual_kwh": _r(m("pv"), 0), "wind_annual_kwh": _r(m("wind"), 0),
            "annual_range_kwh": [_r(min(acc["gen"]), 0), _r(max(acc["gen"]), 0)],     # худший / лучший год из 6
            "pv_kwh_per_kwp_year": _r(yield_kwp * 365, 0),
            "monthly_kwh": {"pv": monthly["pv"], "wind": monthly["wind"], "load": monthly["load"]},
        },
        "energy": {
            "coverage_pct": _r(100 * (1 - unserved / load_y), 1) if load_y else None,
            "import_kwh": _r(m("imp"), 0), "export_kwh": _r(m("exp"), 0),
            "unmet_kwh": _r(m("unm"), 0), "curtailed_kwh": _r(m("cur"), 0),
            "monthly_import_kwh": monthly["imp"], "monthly_export_kwh": monthly["exp"],
        },
        "economics": {k: (_r(v, 1) if isinstance(v, float) else v) for k, v in eco.items() if k != "cumulative"}
                     | {"cumulative": [_r(c, 0) for c in eco["cumulative"]],
                        "payback_range_years": [_r(v, 1) for v in eco["payback_range_years"]]},
        "typical_days": {"january": typical(1), "july": typical(7)},
        "suggested_pv_kw": _r(lstat["daily_kwh"] * 1.1 / yield_kwp, 1) if yield_kwp > 0 else None,
        "n_weather_years": ny,
    }