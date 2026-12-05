"""Inference API for the Azure hydrology deployment."""

from __future__ import annotations

import json
import os
import time
from typing import Any

from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobClient
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

STATIONS = ("11525670", "11150500", "11454000")
HORIZONS = (1, 6, 24)
ALLOWED_HOURS = (24, 72, 168, 720)
STATION_INFO = {
    "11525670": {
        "name": "Indian C near Douglas City, CA",
        "latitude": 40.6518,
        "longitude": -122.9144,
        "coordinateLabel": "40.6518 N, 122.9144 W",
    },
    "11150500": {
        "name": "Salinas River near Bradley, CA",
        "latitude": 35.9302,
        "longitude": -120.8688,
        "coordinateLabel": "35.9302 N, 120.8688 W",
    },
    "11454000": {
        "name": "Putah Creek near Winters, CA",
        "latitude": 38.5152,
        "longitude": -122.0819,
        "coordinateLabel": "38.5152 N, 122.0819 W",
    },
}
ACCOUNT = os.getenv("AZURE_STORAGE_ACCOUNT", "sthidrogkiq7v7oc3lns")
CONTAINER = os.getenv("AZURE_STORAGE_CONTAINER", "gold")
SERVING_STATE_BLOB = os.getenv(
    "SERVING_STATE_BLOB", "serving/serving_state.json"
)
MODEL_METRICS_BLOB = os.getenv(
    "MODEL_METRICS_BLOB", "serving/model_metrics.json"
)
CACHE_SECONDS = int(os.getenv("SERVING_CACHE_SECONDS", "60"))

_cache: dict[str, Any] = {"at": 0.0, "data": None}
_metrics_cache: dict[str, Any] = {"at": 0.0, "data": None}

app = FastAPI(
    title="Hydrology Inference API",
    version="0.2.0",
    description="Azure API for hydrology observations and predictions.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


def normalize_serving(payload: dict) -> dict:
    if isinstance(payload.get("stations"), dict):
        return payload
    stations = {}
    observations = {}
    predictions = {}
    for station_id, item in payload.items():
        if not isinstance(item, dict) or "observed" not in item:
            continue
        info = STATION_INFO.get(station_id, {})
        stations[station_id] = {
            "id": station_id,
            **info,
            "currentStage": item.get("currentStage"),
            "change6h": item.get("change6h", 0),
            "change24h": item.get("change24h", 0),
            "discharge": item.get("discharge", 0),
            "model": item.get("model", {}),
            "models": item.get("models", {}),
            "updatedAt": item.get("updatedAt"),
        }
        observations[station_id] = item.get("observed", [])
        predictions[station_id] = item.get("predictions", [])
    first_model = next(
        (station.get("model", {}) for station in stations.values() if station.get("model")),
        {},
    )
    return {
        "generated_at": None,
        "dataset_version": first_model.get("datasetVersion"),
        "model_version": first_model.get("version") or "unknown",
        "features": first_model.get("features", 48),
        "trained_at": first_model.get("trainedAt") or "unknown",
        "stations": stations,
        "observations": observations,
        "predictions": predictions,
    }


def load_metrics() -> dict:
    now = time.time()
    if _metrics_cache["data"] is not None and now - _metrics_cache["at"] < CACHE_SECONDS:
        return _metrics_cache["data"]
    url = f"https://{ACCOUNT}.blob.core.windows.net/{CONTAINER}/{MODEL_METRICS_BLOB}"
    client = BlobClient.from_blob_url(url, credential=DefaultAzureCredential())
    payload = json.loads(client.download_blob().readall())
    _metrics_cache["at"] = now
    _metrics_cache["data"] = payload
    return payload


def load_serving() -> dict:
    now = time.time()
    if _cache["data"] is not None and now - _cache["at"] < CACHE_SECONDS:
        return _cache["data"]
    url = f"https://{ACCOUNT}.blob.core.windows.net/{CONTAINER}/{SERVING_STATE_BLOB}"
    client = BlobClient.from_blob_url(url, credential=DefaultAzureCredential())
    payload = json.loads(client.download_blob().readall())
    payload = normalize_serving(payload)
    _cache["at"] = now
    _cache["data"] = payload
    return payload


@app.get("/health")
def health() -> JSONResponse:
    try:
        data = load_serving()
    except Exception as exc:  # noqa: BLE001
        return JSONResponse(
            status_code=503,
            content={
                "status": "degraded",
                "environment": os.getenv("ENVIRONMENT", "unset"),
                "storage_account": ACCOUNT,
                "model": "unavailable",
                "detail": str(exc)[:200],
            },
        )
    stations = data.get("stations", {})
    generated = max(
        (item.get("updatedAt", 0) for item in stations.values()),
        default=None,
    )
    return JSONResponse(
        status_code=200,
        content={
            "status": "ok",
            "environment": os.getenv("ENVIRONMENT", "unset"),
            "storage_account": ACCOUNT,
            "model": "loaded",
            "generated_at": generated,
            "stations": len(stations),
        },
    )


@app.get("/stations")
def stations() -> dict:
    data = load_serving()
    stations = [
        {"id": key, **value} for key, value in data.get("stations", {}).items()
    ]
    return {"stations": stations, "horizons": list(HORIZONS)}


@app.get("/dashboard")
def dashboard(
    station_id: str = Query(..., min_length=1),
    horizon: int = Query(6),
    hours: int = Query(72),
) -> dict:
    if station_id not in STATIONS:
        raise HTTPException(status_code=404, detail="unknown station")
    if horizon not in HORIZONS:
        raise HTTPException(
            status_code=400, detail="horizon must be one of 1, 6, 24"
        )
    if hours not in ALLOWED_HOURS:
        raise HTTPException(
            status_code=400, detail="hours must be one of 24, 72, 168, 720"
        )

    data = load_serving()
    station = data.get("stations", {}).get(station_id)
    if not station:
        raise HTTPException(status_code=404, detail="station not in serving data")

    model_info = station.get("models", {}).get(str(horizon)) or station.get(
        "model", {}
    )
    observations = data.get("observations", {}).get(station_id, [])
    predictions = data.get("predictions", {}).get(station_id, [])
    if not observations:
        raise HTTPException(status_code=503, detail="observations not available")
    cutoff = observations[-1]["t"] - hours * 60 * 60 * 1000
    observations = [point for point in observations if point["t"] >= cutoff]

    historical = {item["horizon"]: item["value"] for item in predictions}
    current = float(station.get("currentStage", observations[-1]["value"]))
    offsets = {
        str(item): round(historical[item] - current, 3)
        for item in HORIZONS
        if item in historical
    }
    model_name = f"hydrology-{station_id}-h{horizon}"
    try:
        metrics = load_metrics().get(station_id, {}).get(str(horizon))
    except Exception:  # noqa: BLE001
        metrics = None

    return {
        "station": {
            **station,
            "currentStage": current,
            "discharge": station.get("discharge", 0),
            "trend": 0,
            "amplitude": 0,
            "phase": 0,
            "seed": 0,
            "trainedAt": station.get("model", {}).get("trainedAt", ""),
            "predictionOffsets": offsets,
            "metrics": {
                str(item): {
                    "mae": 0.0,
                    "rmse": 0.0,
                    "bias": 0.0,
                    "nse": 0.0,
                    "kge": 0.0,
                }
                for item in HORIZONS
            },
        },
        "horizon": horizon,
        "observed": observations,
        "predictions": predictions,
        "currentStage": current,
        "change6h": station.get("change6h", 0),
        "change24h": station.get("change24h", 0),
        "discharge": station.get("discharge", 0),
        "metrics": metrics,
        "model": {
            "name": model_info.get("name") or model_name,
            "version": model_info.get("version")
            or station.get("model", {}).get("version")
            or data.get("model_version", "unknown"),
            "features": model_info.get("features", 48),
            "trainedAt": model_info.get("trainedAt", ""),
        },
        "updatedAt": station.get("updatedAt"),
    }


@app.get("/predict")
def predict(
    station_id: str = Query(..., min_length=1),
    horizon: int = Query(6),
) -> dict:
    if station_id not in STATIONS:
        raise HTTPException(status_code=404, detail="unknown station")
    if horizon not in HORIZONS:
        raise HTTPException(
            status_code=400, detail="horizon must be one of 1, 6, 24"
        )
    payload = dashboard(station_id=station_id, horizon=horizon, hours=72)
    prediction = next(
        (item for item in payload["predictions"] if int(item["horizon"]) == horizon),
        None,
    )
    if prediction is None:
        raise HTTPException(status_code=404, detail="prediction not available")
    return {
        "station_id": station_id,
        "station_name": payload["station"].get("name"),
        "horizon": horizon,
        "target_time": prediction["t"],
        "y_pred": prediction["value"],
        "model_version": payload["model"]["name"],
    }
