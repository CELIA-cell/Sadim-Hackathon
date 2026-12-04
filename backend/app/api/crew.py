from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.security import onboard_only
from app.schemas.crew import CrewHistory, CrewStatus
from app.services import crew_service, data_store

router = APIRouter(prefix="/crew", tags=["Crew Monitoring / Crew History (profil 1)"], dependencies=[Depends(onboard_only)])


@router.get("", response_model=list[CrewStatus], summary="État de santé de chaque astronaute")
def list_crew(as_of_day: Optional[float] = Query(None, ge=0, description="Jour de mission (défaut : dernier relevé)")):
    return crew_service.list_status(as_of_day)


@router.get("/{crew_id}", response_model=CrewStatus, summary="État détaillé d'un astronaute")
def get_crew(crew_id: str, as_of_day: Optional[float] = Query(None, ge=0)):
    status = crew_service.get_status(crew_id, as_of_day)
    if status is None:
        raise HTTPException(404, f"Astronaute {crew_id} introuvable.")
    return status


@router.get("/{crew_id}/history", response_model=CrewHistory, summary="Historique médical quotidien et tendances")
def crew_history(crew_id: str, from_day: int = Query(0, ge=0), to_day: Optional[int] = Query(None, ge=0)):
    h = crew_service.history(crew_id, from_day, to_day)
    if h is None:
        raise HTTPException(404, f"Astronaute {crew_id} introuvable.")
    return h


@router.get("/{crew_id}/timeseries", summary="Série temporelle brute (pour les graphiques)")
def timeseries(crew_id: str, from_day: float = Query(0, ge=0), to_day: Optional[float] = Query(None, ge=0),
               every_n: int = Query(12, ge=1, le=288, description="1 point sur N (12 = 1 point par heure)")):
    idx = data_store.biometrics_by_crew().get(crew_id)
    if idx is None:
        raise HTTPException(404, f"Astronaute {crew_id} introuvable.")
    to_day = idx["days"][-1] if to_day is None else to_day
    rows = data_store.rows_between(idx, from_day - 1e-9, to_day)[::every_n]
    return {"crew_id": crew_id, "points": rows}
