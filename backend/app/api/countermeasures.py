from fastapi import APIRouter, Depends, HTTPException

from app.core.security import onboard_only
from app.schemas.health import CountermeasureDecision
from app.services import alert_service
from app.services import countermeasure_service as cms

router = APIRouter(prefix="/countermeasures", tags=["Countermeasure Management (profil 1)"], dependencies=[Depends(onboard_only)])


@router.get("", summary="Catalogue autorisé + contre-mesures proposées en attente de validation")
def overview():
    alerts = alert_service.list_alerts(limit=1000)
    return {"catalogue": cms.catalogue(),
            "pending": [a for a in alerts if a.get("countermeasure") and a["countermeasure"]["status"] == "PROPOSED"],
            "decided": [a for a in alerts if a.get("countermeasure") and a["countermeasure"]["status"] != "PROPOSED"]}


@router.post("/{alert_id}/decision", summary="Valider ou rejeter la contre-mesure proposée pour une alerte")
def decide(alert_id: str, body: CountermeasureDecision):
    try:
        cms.decide(alert_id, body.approved, body.validated_by, body.note)
    except cms.NotFound:
        raise HTTPException(404, "Alerte ou contre-mesure introuvable.")
    except cms.InvalidState as e:
        raise HTTPException(409, str(e))
    except cms.InsufficientStock as e:
        raise HTTPException(409, str(e))
    return {"alert": alert_service.get_alert(alert_id), "inventory": cms.inventory_view()}
