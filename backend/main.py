from datetime import date as Date
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from src import predict as pr

app = FastAPI(title="Solar & Wind Forecast API")
app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])


@app.get("/health")
def health():
    return {"status": "ok", "sites": len(pr.SITES)}


@app.get("/locations")
def locations():
    return [{"name": n, "lat": s["lat"], "lon": s["lon"]} for n, s in pr.SITES.items()]


@app.get("/predict")
def predict(lat: float, lon: float, date: Date,
            type: Literal["solar", "wind"],
            capacity_kw: Optional[float] = Query(None, gt=0)):
    if not pr.in_region(lat, lon):
        raise HTTPException(400, "Point is outside the supported region "
                                 "(southern Russia: lat 43-50, lon 33-50).")
    return pr.predict_day(lat, lon, date, type, capacity_kw)

from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

@app.get("/")
def root():
    return FileResponse("frontend/index.html")

app.mount("/static", StaticFiles(directory="frontend"), name="static")