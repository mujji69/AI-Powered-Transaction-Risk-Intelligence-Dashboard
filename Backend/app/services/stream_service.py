from __future__ import annotations

import asyncio
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from app.config import settings
from app.models.transaction import KPIOut, TransactionOut
from app.services.detection_service import DetectionService
from app.services.explanation_service import ExplanationService


class StreamService:
    def __init__(self) -> None:
        self.lock = asyncio.Lock()
        self.dataset_rows: list[dict[str, Any]] = []
        self.dataset_index = 0
        self.running = False
        self.task: asyncio.Task | None = None
        self.transactions: deque[TransactionOut] = deque(maxlen=settings.max_recent_transactions)
        self.detection_service = DetectionService()
        self.explanation_service = ExplanationService()

    async def load_dataframe(self, df: pd.DataFrame) -> None:
        required_cols = {"account_id", "timestamp", "amount", "channel", "device_id", "location"}
        missing = required_cols - set(df.columns)
        if missing:
            raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")

        df = df.copy()
        if "id" not in df.columns:
            df["id"] = [f"TXN-SEED-{i:06d}" for i in range(len(df))]
        df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True, errors="coerce")
        df = df.dropna(subset=["timestamp"])

        self.detection_service.train_from_dataframe(df)
        self.dataset_rows = df.to_dict(orient="records")
        self.dataset_index = 0

    async def load_csv_file(self, path: Path) -> None:
        df = pd.read_csv(path)
        await self.load_dataframe(df)

    async def load_json_records(self, records: list[dict[str, Any]]) -> None:
        df = pd.DataFrame(records)
        await self.load_dataframe(df)

    async def import_rows(
        self,
        rows: list[dict[str, Any]],
        prepend: bool = True,
        train_model: bool = False,
    ) -> list[TransactionOut]:
        analyzed: list[TransactionOut] = []
        async with self.lock:
            normalized_rows = [self.detection_service.normalize_transaction(raw) for raw in rows]

            if train_model and normalized_rows:
                training_df = self.detection_service.build_training_dataframe(rows)
                self.detection_service.train_from_dataframe(training_df)
                self.detection_service.reset_runtime_state()

            for tx in normalized_rows:
                detection, _ = self.detection_service.analyze_transaction(tx)
                detection.explanation = self.explanation_service.generate(
                    tx, detection.reasons, detection.status, detection.risk_score
                )
                out = self.detection_service.to_frontend(tx, detection)
                analyzed.append(out)
                self.transactions.appendleft(out) if prepend else self.transactions.append(out)
        return analyzed

    async def train_model(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        async with self.lock:
            training_df = self.detection_service.build_training_dataframe(rows)
            if training_df.empty:
                raise ValueError("No valid rows to train model.")
            self.detection_service.train_from_dataframe(training_df)
            self.detection_service.save_artifacts()
            self.detection_service.reset_runtime_state()
            return self.detection_service.get_model_status()

    async def load_model_artifacts(self) -> dict[str, Any]:
        async with self.lock:
            return self.detection_service.load_artifacts()

    async def start(self) -> None:
        if self.running:
            return
        self.running = True
        self.task = asyncio.create_task(self._stream_loop())

    async def stop(self) -> None:
        self.running = False
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass

    async def _stream_loop(self) -> None:
        while self.running:
            if not self.dataset_rows:
                await asyncio.sleep(settings.stream_interval_seconds)
                continue

            raw = self.dataset_rows[self.dataset_index]
            self.dataset_index = (self.dataset_index + 1) % len(self.dataset_rows)
            raw["timestamp"] = datetime.now(timezone.utc)
            await self.import_rows([raw], prepend=True, train_model=False)
            await asyncio.sleep(settings.stream_interval_seconds)

    async def list_transactions(
        self,
        search: str | None = None,
        channel: str | None = None,
        status: str | None = None,
        limit: int = 150,
    ) -> list[TransactionOut]:
        async with self.lock:
            rows = list(self.transactions)

        if search:
            s = search.lower()
            rows = [r for r in rows if s in r.accountId.lower() or s in r.deviceId.lower()]
        if channel and channel.lower() != "all":
            rows = [r for r in rows if r.channel.lower() == channel.lower()]
        if status and status.lower() != "all":
            rows = [r for r in rows if r.status.lower() == status.lower()]
        return rows[:limit]

    async def stream_since(self, since_iso: str | None = None) -> list[TransactionOut]:
        if not since_iso:
            return await self.list_transactions(limit=30)
        since_dt = datetime.fromisoformat(since_iso.replace("Z", "+00:00"))
        async with self.lock:
            return [t for t in self.transactions if t.timestamp > since_dt]

    async def kpis(self) -> KPIOut:
        async with self.lock:
            rows = list(self.transactions)
        total = len(rows)
        flagged = sum(1 for r in rows if r.status == "flagged")
        suspicious = sum(1 for r in rows if r.status == "suspicious")
        total_risk = sum(r.amount for r in rows if r.status == "flagged")
        return KPIOut(total=total, flagged=flagged, suspicious=suspicious, totalRisk=round(total_risk, 2))

    async def top_alerts(self, limit: int = 6) -> list[dict[str, Any]]:
        async with self.lock:
            rows = list(self.transactions)
        counts: dict[str, dict[str, Any]] = {}
        for row in rows:
            if not row.flagReason:
                continue
            if row.flagReason not in counts:
                counts[row.flagReason] = {
                    "reason": row.flagReason,
                    "count": 0,
                    "status": row.status,
                    "icon": row.flagIcon,
                }
            counts[row.flagReason]["count"] += 1
        return sorted(counts.values(), key=lambda x: x["count"], reverse=True)[:limit]

    async def filters_meta(self) -> dict[str, Any]:
        async with self.lock:
            rows = list(self.transactions)
        channels = sorted({row.channel for row in rows})
        statuses = ["normal", "suspicious", "flagged"]
        return {"channels": channels, "statuses": statuses}

    async def model_status(self) -> dict[str, Any]:
        async with self.lock:
            return self.detection_service.get_model_status()


stream_service = StreamService()
