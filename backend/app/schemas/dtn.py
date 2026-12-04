from typing import Literal, Optional

from pydantic import BaseModel, Field

Priority = Literal["CRITICAL", "ADVISORY", "ROUTINE"]


class PacketSend(BaseModel):
    crew_id: str = "AST-01"
    priority: Priority
    payload_bytes: Optional[int] = Field(None, ge=1, le=1_000_000)
    kind: str = "message"


class AdvanceRequest(BaseModel):
    seconds: float = Field(..., gt=0, le=30 * 86400)


class ProfileSwitch(BaseModel):
    profile_id: Literal["LEO_LINK", "MARS_22M", "SOLAR_BLACKOUT"]


class CustomProfile(BaseModel):
    one_way_light_time_sec: float = Field(..., ge=0)
    bandwidth_kbps: float = Field(..., ge=0)


class ExtraPacket(BaseModel):
    priority: Priority
    at_hour: float = Field(0.0, ge=0)
    crew_id: str = "AST-01"
    payload_bytes: Optional[int] = Field(None, ge=1)


class QueueSimulationRequest(BaseModel):
    duration_hours: float = Field(12.0, gt=0, le=168)
    profile_id: Literal["LEO_LINK", "MARS_22M", "SOLAR_BLACKOUT"] = "MARS_22M"
    rate_multiplier: float = Field(1.0, gt=0, le=200, description="x fois le trafic du journal historique (1 paquet / 5 min)")
    loss_rate: float = Field(0.04, ge=0, le=0.9, description="Probabilité de perte (historique ~4 %)")
    outages_h: list[list[float]] = Field(default_factory=list, description="Fenêtres de blackout [[début_h, fin_h], ...]")
    custom_profile: Optional[CustomProfile] = None
    extra_packets: list[ExtraPacket] = Field(default_factory=list, description="Paquets à injecter (ex. un CRITICAL à t=1,5 h)")
    drain_hours: float = Field(6.0, ge=0, le=72)
    seed: int = 42
