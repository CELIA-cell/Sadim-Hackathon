from fastapi import APIRouter, Depends, HTTPException

from app.core.security import onboard_only
from app.schemas.health import ScenarioRequest
from app.services import simulation_service

router = APIRouter(prefix="/simulation", tags=["Mission Simulation (profil 1)"], dependencies=[Depends(onboard_only)])


@router.get("/scenarios", summary="Scénarios critiques disponibles")
def scenarios():
    return simulation_service.list_scenarios()


@router.post("/run", summary="Lance un scénario (aucun état réel n'est modifié)")
def run(body: ScenarioRequest):
    try:
        return simulation_service.run(body.scenario, body.crew_ids, body.duration_hours, body.severity, body.dtn_profile,
                                      body.rate_multiplier, body.seed, body.as_of_day)
    except KeyError as e:
        raise HTTPException(404, f"Élément introuvable : {e}")
