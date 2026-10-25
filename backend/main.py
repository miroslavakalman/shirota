from datetime import date as Date
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src import calc
from src import predict as pr
from src.weather import WeatherUnavailable

REGION_MSG = "Точка вне поддерживаемого региона (Россия: широта 41–70, долгота 19–180)."

app = FastAPI(title="Solar & Wind Forecast API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get("/health")
def health():
    return {"status": "ok", "sites": len(pr.SITES)}


@app.get("/locations")
def locations():
    return [{"name": n, "lat": s["lat"], "lon": s["lon"]} for n, s in pr.SITES.items()]


@app.get("/predict")
def predict(lat: float, lon: float, date: Date, type: Literal["solar", "wind"],
            capacity_kw: Optional[float] = Query(None, gt=0)):
    if not pr.in_region(lat, lon):
        raise HTTPException(400, REGION_MSG)
    try:
        return pr.predict_day(lat, lon, date, type, capacity_kw)
    except WeatherUnavailable as e:
        raise HTTPException(503, str(e))


# ------------------------- калькулятор -------------------------
class Appliance(BaseModel):
    name: str = ""
    count: int = Field(1, ge=0, le=1000)
    power_w: float = Field(..., ge=0, le=100000)
    hours: float = Field(..., ge=0, le=24)
    period: Literal["day", "night", "any"] = "any"          # день 08-20, ночь 20-08, круглосуточно


class System(BaseModel):
    type: Literal["grid", "hybrid", "offgrid"] = "grid"      # сетевая / гибридная / автономная
    pv_kw: float = Field(0, ge=0, le=1000)
    wind_kw: float = Field(0, ge=0, le=1000)
    wind_hub_m: float = Field(100, ge=10, le=150)
    battery_kwh: float = Field(0, ge=0, le=5000)
    orientation: Literal["south", "se_sw", "e_w"] = "south"


class Economics(BaseModel):
    tariff_kind: Literal["single", "two"] = "single"
    tariff: float = Field(11.46, ge=0)                       # пример из методики: подставьте местный тариф
    tariff_day: float = Field(11.46, ge=0)
    tariff_night: float = Field(5.0, ge=0)
    sell_price: Optional[float] = Field(None, ge=0)           # None или 0 = излишки не продаются
    tariff_growth_pct: float = Field(5, ge=-10, le=50)
    discount_rate_pct: float = Field(10, ge=0, le=50)
    degradation_pct: float = Field(0.5, ge=0, le=5)
    om_pct: float = Field(1.0, ge=0, le=10)                   # обслуживание, % от капзатрат в год
    opex_growth_pct: float = Field(5, ge=-10, le=50)
    battery_life_years: int = Field(10, ge=1, le=40)
    horizon_years: int = Field(20, ge=1, le=40)
    capex_pv_per_kw: float = Field(75000, ge=0)               # ориентир из методики: 70-80 тыс. руб./кВт
    capex_wind_per_kw: float = Field(150000, ge=0)            # ПРЕДПОЛОЖЕНИЕ, уточнить по прайсам
    capex_battery_per_kwh: float = Field(30000, ge=0)         # ПРЕДПОЛОЖЕНИЕ, уточнить по прайсам
    capex_total: Optional[float] = Field(None, ge=0)          # если задано, заменяет расчёт по удельным ценам


class CalcRequest(BaseModel):
    lat: float
    lon: float
    system: System = System()
    appliances: list[Appliance]
    economics: Economics = Economics()


@app.post("/calc")
def run(req: CalcRequest):
    if not pr.in_region(req.lat, req.lon):
        raise HTTPException(400, REGION_MSG)
    apps = [a.model_dump() for a in req.appliances]
    if sum(a["count"] * a["power_w"] * a["hours"] for a in apps) <= 0:
        raise HTTPException(422, "Добавьте хотя бы один прибор с ненулевым потреблением.")
    if req.system.pv_kw + req.system.wind_kw <= 0:
        raise HTTPException(422, "Задайте мощность солнечных панелей или ветрогенератора.")
    try:
        return calc.run_calc(req.lat, req.lon, req.system.model_dump(), apps, req.economics.model_dump())
    except WeatherUnavailable as e:
        raise HTTPException(503, str(e))


@app.get("/defaults")
def defaults():
    return {
        "economics": Economics().model_dump(),
        "appliances": [
            {"name": "Холодильник", "count": 1, "power_w": 200, "hours": 6, "period": "any"},
            {"name": "Освещение (LED)", "count": 6, "power_w": 10, "hours": 6, "period": "night"},
            {"name": "Электроплита", "count": 1, "power_w": 120, "hours": 4, "period": "day"},
            {"name": "Стиральная машина", "count": 1, "power_w": 2000, "hours": 1, "period": "day"},
        ],
    }


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/app/index.html")


app.mount("/app", StaticFiles(directory="frontend", html=True), name="frontend")