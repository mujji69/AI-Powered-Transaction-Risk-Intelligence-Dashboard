from pydantic import BaseModel


class Settings(BaseModel):
    app_name: str = "Smart Transaction Anomaly Detector API"
    app_version: str = "1.0.0"
    stream_interval_seconds: float = 1.5
    max_recent_transactions: int = 500
    high_amount_threshold: float = 500000.0
    off_hours_start: int = 0
    off_hours_end: int = 5
    local_countries: set[str] = {"PK", "PAKISTAN"}
    local_locations: set[str] = {
        "karachi",
        "lahore",
        "islamabad",
        "rawalpindi",
        "faisalabad",
        "multan",
        "peshawar",
        "quetta",
    }


settings = Settings()
