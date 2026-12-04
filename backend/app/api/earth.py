"""Profil 2 : responsable médical sur Terre. Données reçues par le lien DTN : bulletins quotidiens et urgences."""
from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.core.security import earth_only
from app.services import alert_service, crew_service

router = APIRouter(prefix="/earth", tags=["Responsable médical Terre (profil 2)"], dependencies=[Depends(earth_only)])

RECEIVED = ("DELIVERED", "ACKNOWLEDGED")


@router.get("/daily-reports", summary="Bulletin quotidien de chaque astronaute")
def daily_reports(day: Optional[int] = Query(None, ge=0, description="Jour de mission (défaut : dernier jour)")):
    return crew_service.earth_daily_reports(day)


@router.get("/emergencies", summary="Alertes d'urgence (HIGH/CRITICAL) avec leur état d'acheminement DTN")
def emergencies(received_only: bool = Query(False, description="True : uniquement ce qui est déjà arrivé sur Terre")):
    out = []
    for a in alert_service.list_alerts(limit=1000):
        if a["severity"] not in ("HIGH", "CRITICAL"):
            continue
        dtn_status = (a.get("dtn") or {}).get("status") or "NOT_SENT"
        if received_only and dtn_status not in RECEIVED:
            continue
        out.append({"alert_id": a["alert_id"], "crew_id": a["crew_id"], "crew_name": a["crew_name"], "type": a["type"],
                    "severity": a["severity"], "mission_day": a["mission_day"], "risk_score": a["risk_score"],
                    "explanation": a["explanation"], "dtn_status": dtn_status, "dtn": a.get("dtn"),
                    "proposed_countermeasure": (a.get("countermeasure") or {}).get("action_id"),
                    "countermeasure_status": (a.get("countermeasure") or {}).get("status")})
    return out
