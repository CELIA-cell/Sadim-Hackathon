from typing import Dict, Literal, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from bioastra.services import simulation_service


router = APIRouter(
    prefix="/simulation",
    tags=["Mission Simulation"]
)


class SimulationRequest(BaseModel):
    crew_id: str
    scenario: Literal[
        "acute", "ramp", "moderate_pair",
        "sleep_debt", "radiation_event", "sensor_fault"
    ] = "acute"
    link_profile_id: str = "MARS_22M"
    duration_steps: int = Field(default=120, ge=12, le=288,
                                description="Number of 5-minute steps")
    inventory_override: Optional[Dict[str, int]] = Field(
        default=None,
        description="Test a scenario with a custom stock, e.g. {'radioprotectant_doses': 0}")


class DtnEstimateRequest(BaseModel):
    payload_bytes: int = Field(default=512, ge=1)
    link_profile_id: Optional[str] = None


@router.get("/scenarios")
def get_scenarios():

    return {"scenarios": simulation_service.list_scenarios()}


@router.post("/run")
def run_simulation(body: SimulationRequest):
    """Inject a scenario into a copy of recent data. Nothing is saved."""

    try:
        return simulation_service.run_simulation(
            body.crew_id,
            body.scenario,
            body.link_profile_id,
            body.duration_steps,
            body.inventory_override,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/dtn-estimate")
def estimate_dtn(body: DtnEstimateRequest):

    try:
        estimates = simulation_service.estimate_dtn(
            body.payload_bytes, body.link_profile_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return {"payload_bytes": body.payload_bytes, "estimates": estimates}