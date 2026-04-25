from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from typing import Any
from uuid import uuid4

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_recall_fscore_support
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split

from app.config import settings
from app.models.transaction import DetectionResult, TransactionOut
from app.services.risk_engine import blend_scores, classify_risk, confidence_from_score
from app.utils.feature_engineering import (
    count_transactions_in_window,
    engineer_runtime_features,
    engineer_training_features,
    haversine_km,
)


RULE_ICONS = {
    "duplicate_60s": "DUP",
    "amount_5x_avg": "AMT",
    "off_hours_high_amount": "OFF",
    "rapid_geo_atm": "GEO",
    "first_time_international": "INTL",
    "new_device": "DEV",
    "network_risk": "NET",
    "device_integrity_risk": "SEC",
    "intl_combo_risk": "GLOB",
}

CHANNEL_NORMALIZATION = {
    "ATM WITHDRAWALS": "ATM",
    "ATM": "ATM",
    "POS": "POS",
    "IBFT": "ONLINE",
    "BILL PAYMENTS": "ONLINE",
    "ONLINE": "ONLINE",
    "MOBILE BANKING": "MOBILE",
    "MOBILE": "MOBILE",
    "BRANCH": "BRANCH",
}


class DetectionService:
    def __init__(self) -> None:
        self.scaler = StandardScaler()
        self.unsupervised_model = IsolationForest(
            n_estimators=200,
            contamination=0.08,
            random_state=42,
        )
        self.supervised_model = RandomForestClassifier(
            n_estimators=300,
            random_state=42,
            class_weight="balanced_subsample",
            min_samples_leaf=2,
        )
        self.label_order = ["normal", "suspicious", "flagged"]
        self.model_ready = False
        self.model_mode = "unsupervised"
        self.model_version = f"mdl-{uuid4().hex[:8]}"
        self.model_metrics: dict[str, Any] = {}
        self.last_training_rows = 0
        self.account_history: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self.account_devices: dict[str, set[str]] = defaultdict(set)
        self.account_countries: dict[str, set[str]] = defaultdict(set)

    def _artifact_paths(self) -> dict[str, Path]:
        artifact_dir = settings.artifact_dir
        return {
            "dir": artifact_dir,
            "supervised": artifact_dir / "supervised_model.pkl",
            "unsupervised": artifact_dir / "unsupervised_model.pkl",
            "scaler": artifact_dir / "scaler.pkl",
            "meta": artifact_dir / "model_meta.json",
        }

    def reset_runtime_state(self) -> None:
        self.account_history.clear()
        self.account_devices.clear()
        self.account_countries.clear()

    @staticmethod
    def _normalize_label(value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip().lower()
        mapping = {
            "normal": "normal",
            "safe": "normal",
            "0": "normal",
            "suspicious": "suspicious",
            "review": "suspicious",
            "1": "suspicious",
            "flagged": "flagged",
            "fraud": "flagged",
            "high_risk": "flagged",
            "2": "flagged",
        }
        return mapping.get(text)

    def build_training_dataframe(self, rows: list[dict[str, Any]]) -> pd.DataFrame:
        normalized_rows = []
        labels: list[str | None] = []
        for raw in rows:
            tx = self.normalize_transaction(raw)
            normalized_rows.append(tx)
            label = self._normalize_label(raw.get("label"))
            if label is None:
                label = self._normalize_label(raw.get("status"))
            labels.append(label)
        df = pd.DataFrame(normalized_rows)
        if labels:
            df["label"] = labels
        return df

    def train_from_dataframe(self, df: pd.DataFrame) -> None:
        features = engineer_training_features(df)
        if features.empty:
            self.model_ready = False
            self.model_metrics = {"status": "no_features"}
            return
        self.last_training_rows = len(features)
        self.model_version = f"mdl-{uuid4().hex[:8]}"

        labels = None
        if "label" in df.columns:
            labels = df["label"].map(self._normalize_label)
            labels = labels[labels.notna()]
            if len(labels) != len(features):
                # Align feature rows with non-null labels only.
                valid_idx = df["label"].map(self._normalize_label).notna().values
                features = features.loc[valid_idx]
                labels = labels.reset_index(drop=True)

        if labels is not None and not labels.empty and labels.nunique() >= 2:
            x = features.values
            y = labels.values
            try:
                x_train, x_test, y_train, y_test = train_test_split(
                    x, y, test_size=0.2, random_state=42, stratify=y
                )
                self.supervised_model.fit(x_train, y_train)
                y_pred = self.supervised_model.predict(x_test)
                accuracy = float(accuracy_score(y_test, y_pred))
                precision, recall, f1, _ = precision_recall_fscore_support(
                    y_test, y_pred, labels=self.label_order, average=None, zero_division=0
                )
                self.model_metrics = {
                    "status": "trained",
                    "mode": "supervised",
                    "rows": len(features),
                    "accuracy": round(accuracy, 4),
                    "per_class": {
                        label: {
                            "precision": round(float(precision[i]), 4),
                            "recall": round(float(recall[i]), 4),
                            "f1": round(float(f1[i]), 4),
                        }
                        for i, label in enumerate(self.label_order)
                    },
                }
                self.model_mode = "supervised"
                self.model_ready = True
                return
            except ValueError:
                # Not enough class samples for stratified split; continue with unsupervised fallback.
                pass

        x = features.values
        x_scaled = self.scaler.fit_transform(x)
        self.unsupervised_model.fit(x_scaled)
        self.model_mode = "unsupervised"
        self.model_metrics = {
            "status": "trained",
            "mode": "unsupervised",
            "rows": len(features),
            "note": "No valid supervised labels were provided; IsolationForest active.",
        }
        self.model_ready = True

    def save_artifacts(self) -> dict[str, Any]:
        paths = self._artifact_paths()
        paths["dir"].mkdir(parents=True, exist_ok=True)
        joblib.dump(self.supervised_model, paths["supervised"])
        joblib.dump(self.unsupervised_model, paths["unsupervised"])
        joblib.dump(self.scaler, paths["scaler"])
        meta = {
            "version": self.model_version,
            "mode": self.model_mode,
            "ready": self.model_ready,
            "trained_rows": self.last_training_rows,
            "metrics": self.model_metrics,
            "label_order": self.label_order,
        }
        paths["meta"].write_text(json.dumps(meta, indent=2), encoding="utf-8")
        return {"saved": True, "artifactDir": str(paths["dir"]), "metaPath": str(paths["meta"])}

    def load_artifacts(self) -> dict[str, Any]:
        paths = self._artifact_paths()
        if not paths["meta"].exists():
            return {"loaded": False, "reason": "meta_not_found", "artifactDir": str(paths["dir"])}

        meta = json.loads(paths["meta"].read_text(encoding="utf-8"))
        if paths["supervised"].exists():
            self.supervised_model = joblib.load(paths["supervised"])
        if paths["unsupervised"].exists():
            self.unsupervised_model = joblib.load(paths["unsupervised"])
        if paths["scaler"].exists():
            self.scaler = joblib.load(paths["scaler"])

        self.model_version = str(meta.get("version", self.model_version))
        self.model_mode = str(meta.get("mode", self.model_mode))
        self.model_ready = bool(meta.get("ready", False))
        self.last_training_rows = int(meta.get("trained_rows", 0))
        self.model_metrics = meta.get("metrics", {})
        loaded_label_order = meta.get("label_order")
        if isinstance(loaded_label_order, list) and loaded_label_order:
            self.label_order = [str(x) for x in loaded_label_order]

        return {
            "loaded": True,
            "artifactDir": str(paths["dir"]),
            "version": self.model_version,
            "mode": self.model_mode,
            "trained_rows": self.last_training_rows,
        }

    def _country_for_tx(self, tx: dict[str, Any]) -> str:
        country = str(tx.get("country", "")).upper().strip()
        if country:
            return country
        location = str(tx.get("location", "")).lower().strip()
        if location in settings.local_locations:
            return "PK"
        return "INTL"

    def _is_international(self, tx: dict[str, Any]) -> bool:
        is_international = tx.get("is_international")
        if is_international is not None:
            if isinstance(is_international, bool):
                return is_international
            if isinstance(is_international, str):
                return is_international.strip().lower() in {"true", "1", "yes", "y"}
        return self._country_for_tx(tx) not in settings.local_countries

    @staticmethod
    def _to_bool(value: Any) -> bool:
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return bool(value)
        if isinstance(value, str):
            return value.strip().lower() in {"true", "1", "yes", "y"}
        return False

    def _evaluate_rules(self, tx: dict[str, Any], history: list[dict[str, Any]]) -> tuple[float, list[str]]:
        score = 0.0
        reasons: list[str] = []
        now = tx["timestamp"]
        amount = float(tx["amount"])
        account_avg = (
            np.mean([float(t["amount"]) for t in history]) if history else amount
        )

        if account_avg > 0 and amount > (5 * account_avg):
            score += 35
            reasons.append("amount_5x_avg")

        duplicate_hit = any(
            abs((now - t["timestamp"]).total_seconds()) <= 60 and float(t["amount"]) == amount
            for t in history
        )
        if duplicate_hit:
            score += 45
            reasons.append("duplicate_60s")

        if settings.off_hours_start <= now.hour < settings.off_hours_end and amount >= settings.high_amount_threshold:
            score += 40
            reasons.append("off_hours_high_amount")

        atm_recent = [
            t
            for t in history
            if str(t["channel"]).upper() == "ATM"
            and (now - t["timestamp"]) <= timedelta(minutes=10)
        ]
        if str(tx["channel"]).upper() == "ATM" and atm_recent:
            moved = any(
                haversine_km(str(t["location"]), str(tx["location"])) > 100
                for t in atm_recent
            )
            if moved:
                score += 40
                reasons.append("rapid_geo_atm")

        current_country = self._country_for_tx(tx)
        seen_countries = self.account_countries[tx["account_id"]]
        has_seen_international = any(c not in settings.local_countries for c in seen_countries)
        if self._is_international(tx) and not has_seen_international:
            score += 20
            reasons.append("first_time_international")

        # Additional enterprise-style risk signals available in imported datasets.
        is_new_device = self._to_bool(tx.get("new_device"))
        has_vpn = self._to_bool(tx.get("vpn"))
        has_proxy = self._to_bool(tx.get("proxy"))
        is_rooted = self._to_bool(tx.get("rooted"))
        is_emulator = self._to_bool(tx.get("emulator"))
        is_international = self._is_international(tx)

        if is_new_device:
            score += 12
            reasons.append("new_device")

        if has_vpn or has_proxy:
            score += 18
            reasons.append("network_risk")

        if is_rooted or is_emulator:
            score += 15
            reasons.append("device_integrity_risk")

        if is_international and (is_new_device or has_vpn or has_proxy):
            score += 20
            reasons.append("intl_combo_risk")

        return min(score, 100.0), reasons

    def _ml_score(self, feature_row: dict[str, float]) -> float:
        if not self.model_ready:
            return 30.0
        if self.model_mode == "supervised":
            x = np.array([list(feature_row.values())], dtype=float)
            probs = self.supervised_model.predict_proba(x)[0]
            classes = list(self.supervised_model.classes_)
            prob_map = {cls: float(probs[i]) for i, cls in enumerate(classes)}
            p_normal = prob_map.get("normal", 0.0)
            p_suspicious = prob_map.get("suspicious", 0.0)
            p_flagged = prob_map.get("flagged", 0.0)
            return round((p_suspicious * 60.0) + (p_flagged * 100.0) + (p_normal * 5.0), 2)
        x = np.array([list(feature_row.values())], dtype=float)
        x_scaled = self.scaler.transform(x)
        raw = float(self.unsupervised_model.decision_function(x_scaled)[0])
        clipped = max(-0.5, min(0.5, raw))
        return round(((0.5 - clipped) / 1.0) * 100.0, 2)

    def _supervised_status_confidence(
        self, feature_row: dict[str, float]
    ) -> tuple[str | None, float | None]:
        if not self.model_ready or self.model_mode != "supervised":
            return None, None
        x = np.array([list(feature_row.values())], dtype=float)
        probs = self.supervised_model.predict_proba(x)[0]
        classes = list(self.supervised_model.classes_)
        best_idx = int(np.argmax(probs))
        label = str(classes[best_idx])
        confidence = round(float(probs[best_idx]) * 100.0, 2)
        return label, confidence

    def analyze_transaction(self, tx: dict[str, Any]) -> tuple[DetectionResult, dict[str, Any]]:
        account_id = tx["account_id"]
        history = self.account_history[account_id]
        account_avg = np.mean([float(t["amount"]) for t in history]) if history else float(tx["amount"])
        tx_count_5m = count_transactions_in_window(history, tx["timestamp"], 5) + 1
        location_changed = bool(history and str(history[-1]["location"]).lower() != str(tx["location"]).lower())

        rule_score, rule_reason_keys = self._evaluate_rules(tx, history)
        feature_row = engineer_runtime_features(
            tx,
            account_avg_amount=account_avg if account_avg > 0 else 1.0,
            tx_count_5m=tx_count_5m,
            location_changed=location_changed,
        )
        ml_score = self._ml_score(feature_row)
        risk_score = round(blend_scores(rule_score, ml_score), 2)
        status = classify_risk(risk_score)
        confidence = round(confidence_from_score(risk_score, status), 2)
        model_status, model_confidence = self._supervised_status_confidence(feature_row)
        if model_status in {"normal", "suspicious", "flagged"}:
            status = model_status
            if model_confidence is not None:
                confidence = max(confidence, model_confidence)

        reason_texts = [k.replace("_", " ") for k in rule_reason_keys]
        if not reason_texts and status != "normal":
            reason_texts.append("anomalous transaction pattern detected by model")

        if status == "normal":
            # Keep normal records noise-free in UI: only suspicious/flagged show detection reasons.
            reason_texts = []
            flag_reason = None
            flag_icon = None
        else:
            flag_reason = ", ".join(reason_texts) if reason_texts else None
            flag_icon = RULE_ICONS.get(rule_reason_keys[0]) if rule_reason_keys else None

        result = DetectionResult(
            status=status,
            risk_score=risk_score,
            confidence=confidence,
            flag_reason=flag_reason,
            flag_icon=flag_icon,
            reasons=reason_texts,
        )

        self.account_history[account_id].append(tx)
        self.account_history[account_id] = self.account_history[account_id][-100:]
        self.account_devices[account_id].add(str(tx["device_id"]))
        self.account_countries[account_id].add(self._country_for_tx(tx))

        return result, feature_row

    def get_model_status(self) -> dict[str, Any]:
        paths = self._artifact_paths()
        return {
            "ready": self.model_ready,
            "mode": self.model_mode,
            "version": self.model_version,
            "trained_rows": self.last_training_rows,
            "metrics": self.model_metrics,
            "artifacts": {
                "directory": str(paths["dir"]),
                "metaExists": paths["meta"].exists(),
            },
        }

    def normalize_transaction(self, raw: dict[str, Any]) -> dict[str, Any]:
        ts = raw.get("timestamp")
        if isinstance(ts, str):
            ts_text = ts.strip()
            parsed_ts: datetime | None = None

            # Fast path for ISO timestamps.
            try:
                parsed_ts = datetime.fromisoformat(ts_text.replace("Z", "+00:00"))
            except ValueError:
                parsed_ts = None

            # Fallback for common CSV date formats like "4/18/2026 9:17".
            if parsed_ts is None:
                candidate_formats = [
                    "%m/%d/%Y %H:%M",
                    "%m/%d/%Y %H:%M:%S",
                    "%m/%d/%Y %I:%M %p",
                    "%Y-%m-%d %H:%M:%S",
                    "%Y-%m-%d %H:%M",
                ]
                for fmt in candidate_formats:
                    try:
                        parsed_ts = datetime.strptime(ts_text, fmt)
                        break
                    except ValueError:
                        continue

            if parsed_ts is None:
                raise ValueError(f"Unsupported timestamp format: {ts_text}")
            ts = parsed_ts

        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)

        return {
            "id": str(raw.get("id") or raw.get("transaction_id") or f"TXN-{uuid4().hex[:12].upper()}"),
            "account_id": str(raw.get("account_id") or raw.get("accountId")),
            "timestamp": ts,
            "amount": float(raw.get("amount", 0)),
            "channel": CHANNEL_NORMALIZATION.get(str(raw.get("channel", "ONLINE")).upper(), "ONLINE"),
            "device_id": str(raw.get("device_id") or raw.get("deviceId") or "UNKNOWN"),
            "location": str(raw.get("location") or raw.get("geoTag") or "Unknown"),
            "country": raw.get("country") or raw.get("ipCountry"),
            "is_international": raw.get("is_international"),
            "new_device": raw.get("newDevice") if raw.get("newDevice") is not None else raw.get("new_device"),
            "vpn": raw.get("vpn"),
            "proxy": raw.get("proxy"),
            "rooted": raw.get("rooted"),
            "emulator": raw.get("emulator"),
        }

    def to_frontend(self, tx: dict[str, Any], result: DetectionResult) -> TransactionOut:
        return TransactionOut(
            id=tx["id"],
            accountId=tx["account_id"],
            timestamp=tx["timestamp"],
            amount=tx["amount"],
            channel=tx["channel"],
            status=result.status,
            confidence=result.confidence,
            deviceId=tx["device_id"],
            geoTag=tx["location"],
            flagReason=result.flag_reason,
            flagIcon=result.flag_icon,
            riskScore=result.risk_score,
            explanation=result.explanation,
        )
