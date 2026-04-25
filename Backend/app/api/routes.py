from __future__ import annotations

import io
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import APIRouter, File, Header, HTTPException, Request, UploadFile

from app.config import settings
from app.services.stream_service import stream_service

router = APIRouter(prefix="/api", tags=["transactions"])


def _require_admin_key(x_admin_key: str | None) -> None:
    if not x_admin_key or x_admin_key != settings.admin_api_key:
        raise HTTPException(status_code=401, detail="Unauthorized admin access.")


def _mask_identifier(value: str | None, keep: int = 4) -> str:
    if not value:
        return "unknown"
    if len(value) <= keep:
        return "*" * len(value)
    return ("*" * (len(value) - keep)) + value[-keep:]


def _write_audit_event(event: dict[str, Any]) -> None:
    audit_dir: Path = settings.audit_dir
    audit_dir.mkdir(parents=True, exist_ok=True)
    log_file = audit_dir / "events.jsonl"
    with log_file.open("a", encoding="utf-8") as fp:
        fp.write(json.dumps(event, ensure_ascii=True) + "\n")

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
async def train_model_csv(
    request: Request,
    file: UploadFile = File(...),
    x_admin_key: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_admin_key(x_admin_key)
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV file is supported.")
    content = await file.read()
    rows = _csv_to_rows(content)
    try:
        status = await stream_service.train_model(rows)
    except ValueError as exc:
        _write_audit_event(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event": "model_train_csv_failed",
                "source_ip": getattr(request.client, "host", "unknown"),
                "dataset": _mask_identifier(file.filename),
                "rows": len(rows),
                "reason": str(exc),
            }
        )
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    _write_audit_event(
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": "model_train_csv_success",
            "source_ip": getattr(request.client, "host", "unknown"),
            "dataset": _mask_identifier(file.filename),
            "rows": len(rows),
            "model_version": status.get("version"),
            "model_mode": status.get("mode"),
        }
    )
    return {
        "message": "Model training completed.",
        "modelTrained": True,
        "modelMode": status.get("mode"),
        "modelVersion": status.get("version"),
        "metrics": status.get("metrics"),
    }


@router.post("/model/train/json")
async def train_model_json(
    request: Request,
    payload: Any,
    x_admin_key: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_admin_key(x_admin_key)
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
        _write_audit_event(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event": "model_train_json_failed",
                "source_ip": getattr(request.client, "host", "unknown"),
                "rows": len(rows),
                "reason": str(exc),
            }
        )
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    _write_audit_event(
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": "model_train_json_success",
            "source_ip": getattr(request.client, "host", "unknown"),
            "rows": len(rows),
            "model_version": status.get("version"),
            "model_mode": status.get("mode"),
        }
    )
    return {
        "message": "Model training completed.",
        "modelTrained": True,
        "modelMode": status.get("mode"),
        "modelVersion": status.get("version"),
        "metrics": status.get("metrics"),
    }
