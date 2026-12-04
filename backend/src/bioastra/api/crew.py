from fastapi import APIRouter, HTTPException, Query

from bioastra.services import crew_service


router = APIRouter(
    prefix="/crew",
    tags=["Crew Monitoring"]
)


@router.get("/")
def get_crew():

    return crew_service.get_crew_overview()


@router.get("/{crew_id}")
def get_crew_details(crew_id: str):

    result = crew_service.get_crew_details(crew_id)

    if result is None:

        raise HTTPException(
            status_code=404,
            detail="Astronaut not found"
        )

    return result


@router.get("/{crew_id}/history")
def get_crew_history(
    crew_id: str,
    limit: int = Query(default=100, ge=1, le=1000)
):

    result = crew_service.get_crew_history(
        crew_id,
        limit
    )

    if result is None:

        raise HTTPException(
            status_code=404,
            detail="Astronaut not found"
        )

    return result