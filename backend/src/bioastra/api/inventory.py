from fastapi import APIRouter, HTTPException

from bioastra.services import inventory_service


router = APIRouter(
    prefix="/inventory",
    tags=["Ship Inventory"]
)


@router.get("/")
def get_inventory():

    return inventory_service.get_inventory_overview()


@router.get("/{resource_id}")
def get_inventory_item_details(resource_id: str):

    result = inventory_service.get_inventory_item_details(resource_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Inventory item not found"
        )

    return result