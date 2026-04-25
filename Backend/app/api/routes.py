from __future__ import annotations

import io
import json
from typing import Any

import pandas as pd
from fastapi import APIRouter, File, HTTPException, UploadFile

from app.services.stream_service import stream_service

router = APIRouter(prefix="/api", tags=["transactions"])

def _csv_to_rows(content: bytes) -> list[dict[str, Any]]:
    try:
        df = pd.read_csv(io.StringIO(content.decode("utf-8")))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid CSV format: {exc}") from exc

    normalized_columns = {col.strip() for col in df.columns}
    required_cols = {"account_id", "timestamp", "amount", "channel", "device_id", "location"}
    missing = required_cols - normalized_columns
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing required columns: {sorted(missing)}")
    return df.to_dict(orient="records")


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/transactions")
async def get_transactions(
    search: str | None = None,
    channel: str | None = None,
    status: str | None = None,
    limit: int = 150,
) -> list[dict[str, Any]]:
    rows = await stream_service.list_transactions(search, channel, status, limit)
    return [row.model_dump(mode="json") for row in rows]


@router.get("/transactions/stream")
async def get_stream(since: str | None = None) -> list[dict[str, Any]]:
    rows = await stream_service.stream_since(since)
    return [row.model_dump(mode="json") for row in rows]


@router.get("/kpis")
async def get_kpis() -> dict[str, Any]:
    return (await stream_service.kpis()).model_dump()


@router.get("/alerts/top")
async def get_top_alerts(limit: int = 6) -> list[dict[str, Any]]:
    return await stream_service.top_alerts(limit)


@router.get("/filters/meta")
async def get_filters_meta() -> dict[str, Any]:
    return await stream_service.filters_meta()

@router.get("/model/status")
async def get_model_status() -> dict[str, Any]:
    return await stream_service.model_status()


@router.post("/import/csv")
async def import_csv(file: UploadFile = File(...)) -> dict[str, Any]:
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV file is supported.")
    content = await file.read()
    rows = _csv_to_rows(content)
    imported = await stream_service.import_rows(rows, prepend=True, train_model=False)
    model_status = await stream_service.model_status()
    return {
        "message": f"Imported {len(imported)} transactions from CSV",
        "count": len(imported),
        "modelTrained": False,
        "modelMode": model_status.get("mode"),
        "modelVersion": model_status.get("version"),
        "transactions": [x.model_dump(mode="json") for x in imported],
    }


@router.post("/import/json")
async def import_json(payload: Any) -> dict[str, Any]:
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid JSON payload: {exc}") from exc
    rows = payload if isinstance(payload, list) else [payload]
    if not rows:
        raise HTTPException(status_code=400, detail="Empty payload.")
    imported = await stream_service.import_rows(rows, prepend=True, train_model=False)
    model_status = await stream_service.model_status()
    return {
        "message": f"Imported {len(imported)} transactions from JSON",
        "count": len(imported),
        "modelTrained": False,
        "modelMode": model_status.get("mode"),
        "modelVersion": model_status.get("version"),
        "transactions": [x.model_dump(mode="json") for x in imported],
    }


@router.post("/model/train/csv")
async def train_model_csv(file: UploadFile = File(...)) -> dict[str, Any]:
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV file is supported.")
    content = await file.read()
    rows = _csv_to_rows(content)
    try:
        status = await stream_service.train_model(rows)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "message": "Model training completed.",
        "modelTrained": True,
        "modelMode": status.get("mode"),
        "modelVersion": status.get("version"),
        "metrics": status.get("metrics"),
    }


@router.post("/model/train/json")
async def train_model_json(payload: Any) -> dict[str, Any]:
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid JSON payload: {exc}") from exc
    rows = payload if isinstance(payload, list) else [payload]
    if not rows:
        raise HTTPException(status_code=400, detail="Empty payload.")
    try:
        status = await stream_service.train_model(rows)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "message": "Model training completed.",
        "modelTrained": True,
        "modelMode": status.get("mode"),
        "modelVersion": status.get("version"),
        "metrics": status.get("metrics"),
    }
