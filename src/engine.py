"""Чистая логика калькулятора: профиль нагрузки, работа батареи по часам, экономика.
Не читает файлов с данными, поэтому легко тестируется."""
import numpy as np

DAY = list(range(8, 20))                        # "день": 08:00-20:00
NIGHT = list(range(20, 24)) + list(range(0, 8))  # "ночь": 20:00-08:00
ORIENT = {"south": 1.0, "se_sw": 0.95, "e_w": 0.80}   # коэффициенты из методики (раздел 2.3)


def load_profile(appliances):
    """Список приборов -> почасовой профиль нагрузки за сутки (кВт) и сводка."""
    prof = np.zeros(24)
    sum_kw = 0.0
    for a in appliances:
        e = a["count"] * a["power_w"] * a["hours"] / 1000.0      # кВт·ч/сутки
        hrs = DAY if a["period"] == "day" else NIGHT if a["period"] == "night" else list(range(24))
        prof[hrs] += e / len(hrs)
        sum_kw += a["count"] * a["power_w"] / 1000.0
    total = float(prof.sum())
    day = float(prof[8:20].sum())
    return prof, {"daily_kwh": total, "day_kwh": day, "night_kwh": total - day,
                  "peak_kw": 0.7 * sum_kw}                         # k одновременности 0,7


def tariff_24(e):
    if e["tariff_kind"] == "two":
        return np.array([e["tariff_day"] if 7 <= h < 23 else e["tariff_night"] for h in range(24)])
    return np.full(24, float(e["tariff"]))


def dispatch(gen, load, cap, grid, export_ok, eta=0.9, dod=0.8, c_rate=0.5, soc0=0.5):
    """Часовая симуляция. gen, load в кВт (= кВт·ч за час), cap в кВт·ч.
    Порядок: нагрузка питается напрямую -> излишки в АКБ -> недостаток из АКБ ->
    остаток излишков продаётся/теряется, остаток нагрузки берётся из сети/не покрыт."""
    n = len(gen)
    e1 = eta ** 0.5                         # КПД на заряд и на разряд по отдельности
    lo, hi = cap * (1 - dod), cap
    soc = lo + (hi - lo) * soc0
    pmax = cap * c_rate
    imp, exp, unm, cur, socs = [0.0] * n, [0.0] * n, [0.0] * n, [0.0] * n, [0.0] * n
    g, l = gen.tolist(), load.tolist()
    for i in range(n):
        gi, li = g[i], l[i]
        if gi >= li:
            sur, defi = gi - li, 0.0
        else:
            sur, defi = 0.0, li - gi
        if cap > 0:
            if sur > 0:
                cin = min(sur, pmax, (hi - soc) / e1)
                if cin > 0:
                    soc += cin * e1
                    sur -= cin
            elif defi > 0:
                out = min(defi, pmax, (soc - lo) * e1)
                if out > 0:
                    soc -= out / e1
                    defi -= out
        if sur > 0:
            if grid and export_ok:
                exp[i] = sur
            else:
                cur[i] = sur
        if defi > 0:
            if grid:
                imp[i] = defi
            else:
                unm[i] = defi
        socs[i] = soc
    return tuple(np.array(x) for x in (imp, exp, unm, cur, socs))


# ---------------- экономика ----------------
def _cash(savings, capex, batt_cost, e, years):
    g, deg, og = e["tariff_growth_pct"] / 100, e["degradation_pct"] / 100, e["opex_growth_pct"] / 100
    rows = []
    for y in range(1, years + 1):
        s = savings * (1 - deg) ** (y - 1) * (1 + g) ** (y - 1)
        om = capex * e["om_pct"] / 100 * (1 + og) ** (y - 1)
        life = e["battery_life_years"]
        rep = batt_cost * (1 + og) ** (y - 1) if (batt_cost > 0 and y % life == 0 and y < years) else 0.0
        rows.append((s, om, rep))
    return rows


def _payback(cum):
    for y in range(1, len(cum)):
        if cum[y] >= 0 > cum[y - 1] or (cum[y] >= 0 and y == 1):
            step = cum[y] - cum[y - 1]
            return (y - 1) + (-cum[y - 1] / step if step else 0)
    return None


def _npv(rate, capex, flows):
    return -capex + sum(f / (1 + rate) ** (i + 1) for i, f in enumerate(flows))


def _irr(capex, flows):
    lo, hi = -0.9, 1.0
    flo, fhi = _npv(lo, capex, flows), _npv(hi, capex, flows)
    if flo * fhi > 0:
        return None
    for _ in range(80):
        mid = (lo + hi) / 2
        fm = _npv(mid, capex, flows)
        if flo * fm <= 0:
            hi = mid
        else:
            lo, flo = mid, fm
    return (lo + hi) / 2


def economics(savings_by_year, annual_gen, capex, batt_cost, e):
    years = int(e["horizon_years"])
    r = e["discount_rate_pct"] / 100
    mean_sav = float(np.mean(savings_by_year))
    rows = _cash(mean_sav, capex, batt_cost, e, years)
    flows = [s - om - rep for s, om, rep in rows]
    cum = [-capex]
    for f in flows:
        cum.append(cum[-1] + f)

    def pb(sv):                                   # окупаемость для заданных годовых сбережений (горизонт до 40 лет)
        fl = [s - om - rep for s, om, rep in _cash(sv, capex, batt_cost, e, max(years, 40))]
        c = [-capex]
        for f in fl:
            c.append(c[-1] + f)
        return _payback(c)

    cost_pv = capex + sum((om + rep) / (1 + r) ** (i + 1) for i, (_, om, rep) in enumerate(rows))
    gen_pv = sum(annual_gen * (1 - e["degradation_pct"] / 100) ** i / (1 + r) ** (i + 1) for i in range(years))
    irr = _irr(capex, flows)
    return {
        "capex": capex,
        "annual_savings": mean_sav,
        "simple_payback_years": capex / mean_sav if mean_sav > 0 else None,
        "payback_years": pb(mean_sav),
        "payback_range_years": [pb(max(savings_by_year)), pb(min(savings_by_year))],  # [лучший год, худший год]
        "npv": _npv(r, capex, flows),
        "irr_pct": None if irr is None else irr * 100,
        "lcoe_rub_per_kwh": cost_pv / gen_pv if gen_pv > 0 else None,
        "cumulative": cum,
    }