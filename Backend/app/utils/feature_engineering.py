from collections import defaultdict
from datetime import datetime, timedelta
from math import radians, sin, cos, asin, sqrt
from typing import Any

import pandas as pd


CHANNEL_MAP = {
    "ATM": 0,
    "POS": 1,
    "IBFT": 2,
    "ONLINE": 3,
    "MOBILE": 4,
    "BRANCH": 5,
}


CITY_COORDS = {
    "karachi": (24.8607, 67.0011),
    "lahore": (31.5204, 74.3587),
    "islamabad": (33.6844, 73.0479),
    "rawalpindi": (33.5651, 73.0169),
    "faisalabad": (31.4504, 73.1350),
    "multan": (30.1575, 71.5249),
    "peshawar": (34.0151, 71.5249),
    "quetta": (30.1798, 66.9750),
}


def haversine_km(loc1: str, loc2: str) -> float:
    p1 = CITY_COORDS.get(loc1.lower())
    p2 = CITY_COORDS.get(loc2.lower())
    if not p1 or not p2:
        return 0.0
    lat1, lon1 = p1
    lat2, lon2 = p2
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    return 6371 * 2 * asin(sqrt(a))


def _off_hours(ts: datetime) -> int:
    return int(0 <= ts.hour < 5)


def engineer_training_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True, errors="coerce")
    df = df.dropna(subset=["timestamp", "amount", "account_id", "channel", "device_id", "location"])
    df = df.sort_values("timestamp")

    account_running_sum = defaultdict(float)
    account_running_count = defaultdict(int)
    last_tx = {}

    rows: list[dict[str, Any]] = []
    for _, row in df.iterrows():
        account_id = str(row["account_id"])
        amount = float(row["amount"])
        ts = row["timestamp"].to_pydatetime()
        channel = str(row["channel"]).upper()
        location = str(row["location"])

        avg_amount = (
            account_running_sum[account_id] / account_running_count[account_id]
            if account_running_count[account_id] > 0
            else amount
        )
        amount_ratio = amount / avg_amount if avg_amount > 0 else 1.0
        prev = last_tx.get(account_id)
        location_changed = int(bool(prev and prev["location"].lower() != location.lower()))
        tx_count_5m = 1
        if prev:
            dt = (ts - prev["timestamp"]).total_seconds()
            tx_count_5m = 2 if dt <= 300 else 1

        rows.append(
            {
                "amount": amount,
                "hour": ts.hour,
                "off_hours": _off_hours(ts),
                "channel_id": CHANNEL_MAP.get(channel, 99),
                "amount_ratio": amount_ratio,
                "tx_count_5m": tx_count_5m,
                "location_changed": location_changed,
            }
        )

        account_running_sum[account_id] += amount
        account_running_count[account_id] += 1
        last_tx[account_id] = {"timestamp": ts, "location": location}

    return pd.DataFrame(rows)


def engineer_runtime_features(
    tx: dict[str, Any],
    account_avg_amount: float,
    tx_count_5m: int,
    location_changed: bool,
) -> dict[str, float]:
    ts = tx["timestamp"]
    return {
        "amount": float(tx["amount"]),
        "hour": float(ts.hour),
        "off_hours": float(_off_hours(ts)),
        "channel_id": float(CHANNEL_MAP.get(str(tx["channel"]).upper(), 99)),
        "amount_ratio": float(tx["amount"] / account_avg_amount) if account_avg_amount > 0 else 1.0,
        "tx_count_5m": float(tx_count_5m),
        "location_changed": float(location_changed),
    }


def count_transactions_in_window(history: list[dict[str, Any]], now: datetime, minutes: int = 5) -> int:
    window_start = now - timedelta(minutes=minutes)
    return sum(1 for item in history if item["timestamp"] >= window_start)
