from fastapi import APIRouter, Depends

from app.core.security import onboard_only
from app.services import countermeasure_service as cms

router = APIRouter(prefix="/inventory", tags=["Medical Inventory (profil 1)"], dependencies=[Depends(onboard_only)])


@router.get("", summary="Ressources médicales disponibles et utilisations restantes par contre-mesure")
def inventory():
    return cms.inventory_view()


@router.post("/reset", summary="(démo) Remet les stocks à leur valeur initiale")
def reset():
    return cms.reset_inventory()
