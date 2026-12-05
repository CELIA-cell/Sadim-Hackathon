from fastapi import APIRouter, HTTPException

from bioastra.services import mission_config_service


router = APIRouter(
    prefix="/countermeasures",
    tags=["Countermeasures"]
)


@router.get("/")
def get_countermeasures():

    result = mission_config_service.get_mission_configuration()

    return {
        "total_countermeasures": result["total_countermeasures"],
        "countermeasures": result["countermeasures"]
    }


@router.get("/{action_id}")
def get_countermeasure_details(action_id: str):

    result = mission_config_service.get_countermeasure_details(action_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Countermeasure not found"
        )

    return result