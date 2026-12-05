from fastapi import APIRouter, HTTPException, Query

from bioastra.services import dtn_service
from bioastra.services import mission_config_service


router = APIRouter(
    prefix="/dtn",
    tags=["Delay-Tolerant Networking"]
)


@router.get("/historical")
def get_historical_packets(
    limit: int = Query(default=100, ge=1, le=1000)
):
    return dtn_service.get_historical_packet_overview(limit)


@router.get("/historical/{packet_id}")
def get_historical_packet_details(packet_id: str):

    result = dtn_service.get_historical_packet_details(packet_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Historical packet not found"
        )

    return result


@router.get("/link-profiles")
def get_dtn_link_profiles():

    result = mission_config_service.get_mission_configuration()

    return {
        "total_link_profiles": result["total_link_profiles"],
        "link_profiles": result["link_profiles"]
    }


@router.get("/link-profiles/{profile_id}")
def get_dtn_link_profile_details(profile_id: str):

    result = mission_config_service.get_dtn_link_profile_details(profile_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="DTN link profile not found"
        )

    return result