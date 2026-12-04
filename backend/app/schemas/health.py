from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class _Loose(BaseModel):
    model_config = ConfigDict(extra="allow")


class Anomaly(_Loose):
    type: str
    severity: str
    confidence: float
    signals: dict[str, Any] = Field(default_factory=dict)
    explanation: str


class ForecastPoint(_Loose):
    hours_ahead: int
    risk_score: float
    lower: float
    upper: float


class RiskAssessment(_Loose):
    crew_id: str
    as_of_day: float
    timestamp: str
    source: str
    model_version: str
    risk_score: float
    risk_level: str
    anomalies: list[Anomaly]
    forecast: list[ForecastPoint] = Field(default_factory=list)
    vitals: dict[str, Any] = Field(default_factory=dict)
    z: dict[str, Optional[float]] = Field(default_factory=dict)
    cabin: dict[str, Any] = Field(default_factory=dict)


class Countermeasure(_Loose):
    action_id: str
    name: str
    indication: str
    required_resource: Optional[str] = None
    units_required: int = 0
    stock_available: Optional[int] = None
    feasible: bool = True
    status: str = "PROPOSED"
    requires_earth_confirmation: bool = False
    warning: Optional[str] = None


class Alert(_Loose):
    alert_id: str
    crew_id: str
    crew_name: str
    type: str
    severity: str
    confidence: float
    mission_day: float
    timestamp: str
    risk_score: float
    explanation: str
    status: str
    countermeasure: Optional[Countermeasure] = None
    dtn: Optional[dict[str, Any]] = None


class AlertStatusUpdate(BaseModel):
    status: Literal["OPEN", "ACKNOWLEDGED", "RESOLVED"]


class CountermeasureDecision(BaseModel):
    approved: bool
    validated_by: str = Field(..., min_length=1, description="Nom / identifiant de la personne qui valide")
    note: Optional[str] = None


class ScenarioRequest(BaseModel):
    scenario: Literal["RADIATION_STORM", "INFECTION_OUTBREAK", "DEHYDRATION_EVENT", "SLEEP_DISRUPTION", "COMMS_BLACKOUT"]
    crew_ids: Optional[list[str]] = None
    duration_hours: float = Field(24.0, gt=0, le=240)
    severity: float = Field(1.0, gt=0, le=2.0)
    dtn_profile: Literal["LEO_LINK", "MARS_22M", "SOLAR_BLACKOUT"] = "MARS_22M"
    rate_multiplier: float = Field(1.0, gt=0, le=100)
    as_of_day: Optional[float] = Field(None, ge=0, description="Jour de mission de départ (défaut : dernier relevé)")
    seed: int = 42
