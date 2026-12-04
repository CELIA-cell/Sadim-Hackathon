from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.security import onboard_only
from app.schemas.health import Alert, AlertStatusUpdate, RiskAssessment
from app.services import alert_service, data_store, ml_service

router = APIRouter(prefix="/health", tags=["Health Alerts / Risk / Forecast / Anomalies (profil 1)"], dependencies=[Depends(onboard_only)])


@router.get("/alerts", response_model=list[Alert], summary="Alertes générées par le système ML")
def alerts(crew_id: Optional[str] = None, severity: Optional[str] = Query(None, pattern="^(LOW|MEDIUM|HIGH|CRITICAL)$"),
           status: Optional[str] = Query(None, pattern="^(OPEN|ACKNOWLEDGED|RESOLVED)$"), min_day: Optional[float] = None,
           limit: int = Query(200, ge=1, le=1000)):
    return alert_service.list_alerts(crew_id, severity, status, min_day, limit)


@router.get("/alerts/{alert_id}", response_model=Alert)
def alert_detail(alert_id: str):
    a = alert_service.get_alert(alert_id)
    if a is None:
        raise HTTPException(404, "Alerte introuvable.")
    return a


@router.post("/alerts/{alert_id}/status", response_model=Alert, summary="Acquitter / résoudre une alerte")
def alert_status(alert_id: str, body: AlertStatusUpdate):
    if alert_service.set_status(alert_id, body.status) is None:
        raise HTTPException(404, "Alerte introuvable.")
    return alert_service.get_alert(alert_id)


@router.post("/scan", summary="Lance la détection sur tout l'équipage et crée les alertes (+ envoi DTN)")
def scan(as_of_day: Optional[float] = Query(None, ge=0), publish: bool = True):
    return alert_service.scan(as_of_day, publish=publish)


@router.post("/replay", summary="Rejoue la mission passée pour générer des alertes de démonstration")
def replay(from_day: float = Query(0, ge=0), to_day: Optional[float] = Query(None, ge=0), step_hours: float = Query(6, gt=0, le=48),
           publish: bool = False):
    to_day = data_store.latest_mission_day() if to_day is None else to_day
    return alert_service.replay(from_day, to_day, step_hours, publish)


@router.get("/risk", response_model=list[RiskAssessment], summary="Scores de risque individuels")
def risk_all(as_of_day: Optional[float] = Query(None, ge=0)):
    return [r for r in (ml_service.assess(a["crew_id"], as_of_day, with_forecast=False) for a in data_store.astronauts()) if r]


@router.get("/risk/{crew_id}", response_model=RiskAssessment)
def risk_one(crew_id: str, as_of_day: Optional[float] = Query(None, ge=0)):
    r = ml_service.assess(crew_id, as_of_day, with_forecast=False)
    if r is None:
        raise HTTPException(404, f"Astronaute {crew_id} introuvable.")
    return r


@router.get("/forecast/{crew_id}", response_model=RiskAssessment, summary="Prévision de risque sur 48 h (pas de 6 h)")
def forecast(crew_id: str, as_of_day: Optional[float] = Query(None, ge=0)):
    r = ml_service.assess(crew_id, as_of_day, with_forecast=True)
    if r is None:
        raise HTTPException(404, f"Astronaute {crew_id} introuvable.")
    return r


@router.get("/anomalies", summary="Anomalies détectées en ce moment (tout l'équipage)")
def anomalies(as_of_day: Optional[float] = Query(None, ge=0)):
    out = []
    for a in data_store.astronauts():
        r = ml_service.assess(a["crew_id"], as_of_day, with_forecast=False)
        if r:
            out += [dict(an, crew_id=a["crew_id"], crew_name=a["name"], as_of_day=r["as_of_day"], risk_score=r["risk_score"]) for an in r["anomalies"]]
    return out
