from pydantic import BaseModel
from typing import Optional


class CrewMember(BaseModel):

    crew_id: str

    crew_name: str

    timestamp_utc: Optional[str] = None

    heart_rate_bpm: Optional[float] = None

    hrv_rmssd_ms: Optional[float] = None

    bp_systolic_mmhg: Optional[float] = None

    bp_diastolic_mmhg: Optional[float] = None

    spo2_pct: Optional[float] = None

    core_temp_c: Optional[float] = None

    sleep_hours_last_24h: Optional[float] = None

    exercise_min_last_24h: Optional[float] = None


class CrewDetails(BaseModel):

    crew_id: str

    crew_name: str


class Biometrics(BaseModel):

    crew_id: str

    timestamp_utc: str

    heart_rate_bpm: Optional[float] = None

    hrv_rmssd_ms: Optional[float] = None

    bp_systolic_mmhg: Optional[float] = None

    bp_diastolic_mmhg: Optional[float] = None

    spo2_pct: Optional[float] = None

    core_temp_c: Optional[float] = None