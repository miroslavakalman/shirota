import numpy as np
from src import engine as en

APPS = [
    dict(count=1, power_w=200, hours=6, period="any"),
    dict(count=6, power_w=10, hours=6, period="night"),
    dict(count=1, power_w=120, hours=4, period="day"),
    dict(count=1, power_w=2000, hours=1, period="day"),
]
ECON = dict(tariff_growth_pct=5, degradation_pct=0.5, opex_growth_pct=5, om_pct=1, battery_life_years=10,
            horizon_years=20, discount_rate_pct=10)


def test_load_matches_teacher_example():
    _, s = en.load_profile(APPS)
    assert abs(s["daily_kwh"] - 4.04) < 0.01          # суточное потребление из методики
    assert abs(s["peak_kw"] - 1.67) < 0.01            # пиковая мощность
    assert abs(s["day_kwh"] + s["night_kwh"] - s["daily_kwh"]) < 1e-9


def test_dispatch_energy_balance():
    gen = np.tile([0] * 7 + [1, 2, 3, 3, 3, 3, 3, 3, 2, 1] + [0] * 7, 30).astype(float)
    load = np.tile(en.load_profile(APPS)[0], 30)
    for cap in (0.0, 5.0):
        imp, exp, unm, cur, soc = en.dispatch(gen, load, cap, True, True)
        loss_and_storage = gen.sum() + imp.sum() - (load.sum() + exp.sum() + cur.sum())
        assert loss_and_storage >= -1e-6                # энергия не появляется из ниоткуда
        if cap == 0:
            assert abs(loss_and_storage) < 1e-6         # без АКБ баланс точный
        else:
            assert soc.min() >= cap * 0.2 - 1e-9 and soc.max() <= cap + 1e-9


def test_no_grid_means_unmet_load_not_import():
    gen, load = np.zeros(24), np.ones(24)
    imp, exp, unm, cur, soc = en.dispatch(gen, load, 0.0, False, False)
    assert imp.sum() == 0 and abs(unm.sum() - 24) < 1e-9


def test_battery_reduces_grid_import():
    gen = np.tile([0] * 8 + [4] * 8 + [0] * 8, 10).astype(float)
    load = np.ones(240)
    no_batt = en.dispatch(gen, load, 0.0, True, False)[0].sum()
    batt = en.dispatch(gen, load, 8.0, True, False)[0].sum()
    assert batt < no_batt


def test_simple_payback_matches_teacher_example():
    r = en.economics([10374.0], 2281, 250000, 0, ECON)
    assert abs(r["simple_payback_years"] - 24.1) < 0.1


def test_two_tariff_array():
    t = en.tariff_24(dict(tariff_kind="two", tariff_day=6.0, tariff_night=3.0))
    assert t[12] == 6.0 and t[2] == 3.0 and t[23] == 3.0 and t[7] == 6.0