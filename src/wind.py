import numpy as np

# Generic 2.5 MW turbine
RATED_KW = 2500
CUT_IN, RATED_SPEED, CUT_OUT = 3.0, 12.0, 25.0
HUB_HEIGHT = 100.0


def wind_at_hub(ws10, ws50, hub=HUB_HEIGHT):
    """Extrapolate to hub height. The shear exponent is computed from
    the two NASA heights (10 m and 50 m)."""
    ws10 = np.maximum(ws10, 0.1)
    ws50 = np.maximum(ws50, 0.1)
    alpha = np.log(ws50 / ws10) / np.log(50 / 10)
    return ws50 * (hub / 50.0) ** alpha


def air_density(temp_c, pressure_kpa):
    return pressure_kpa * 1000 / (287.05 * (temp_c + 273.15))


def power_curve_kw(v, rho=1.225):
    """Output of the turbine in kW, with an air density correction."""
    v = v * (rho / 1.225) ** (1 / 3)
    p = np.zeros_like(v, dtype=float)
    ramp = (v >= CUT_IN) & (v < RATED_SPEED)
    p[ramp] = RATED_KW * (v[ramp] ** 3 - CUT_IN ** 3) / (RATED_SPEED ** 3 - CUT_IN ** 3)
    p[(v >= RATED_SPEED) & (v <= CUT_OUT)] = RATED_KW
    return p