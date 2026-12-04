from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class _Loose(BaseModel):
    model_config = ConfigDict(extra="allow")


class Astronaut(_Loose):
    crew_id: str
    name: str
    role: str


class Vitals(_Loose):
    heart_rate_bpm: Optional[float] = None
    hrv_rmssd_ms: Optional[float] = None
    bp_systolic_mmhg: Optional[float] = None
    bp_diastolic_mmhg: Optional[float] = None
    spo2_pct: Optional[float] = None
    core_temp_c: Optional[float] = None
    sleep_hours_last_24h: Optional[float] = None
    exercise_min_last_24h: Optional[float] = None
    cumulative_rad_msv: Optional[float] = None


class CrewStatus(_Loose):
    crew_id: str
    name: str
    role: str
    as_of_day: float
    timestamp: str
    vitals: Vitals
    risk_score: float
    risk_level: str
    active_anomalies: list[str] = Field(default_factory=list)
    open_alerts: int = 0
    cabin: dict[str, Any] = Field(default_factory=dict)
    model_source: str = "local_baseline"


class CrewHistory(_Loose):
    crew_id: str
    name: str
    from_day: int
    to_day: int
    daily: list[dict[str, Any]]
    trends: dict[str, float]
    alerts: list[dict[str, Any]]
