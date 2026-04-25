from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

TransactionStatus = Literal["normal", "suspicious", "flagged"]


class TransactionIn(BaseModel):
    id: Optional[str] = None
    account_id: str = Field(alias="accountId")
    timestamp: datetime
    amount: float
    channel: str
    device_id: str = Field(alias="deviceId")
    location: str = Field(alias="geoTag")
    country: Optional[str] = None

    model_config = {"populate_by_name": True}


class DetectionResult(BaseModel):
    status: TransactionStatus
    risk_score: float
    confidence: float
    flag_reason: Optional[str] = None
    flag_icon: Optional[str] = None
    reasons: list[str] = []
    explanation: Optional[str] = None


class TransactionOut(BaseModel):
    id: str
    accountId: str
    timestamp: datetime
    amount: float
    channel: str
    status: TransactionStatus
    confidence: float
    deviceId: str
    geoTag: str
    flagReason: Optional[str] = None
    flagIcon: Optional[str] = None
    riskScore: float
    explanation: Optional[str] = None


class KPIOut(BaseModel):
    total: int
    flagged: int
    suspicious: int
    totalRisk: float
