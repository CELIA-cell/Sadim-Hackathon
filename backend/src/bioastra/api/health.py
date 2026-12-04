from fastapi import APIRouter, HTTPException, Query

from bioastra.services import health_service, ml_service

router = APIRouter(
    tags=["Health Assessment"]
)


# ---------------- System health ----------------

@router.get("/health")
async def health_check():

    return {
        "status": "healthy",
        "application": "BioAstra",
        "message": "BioAstra backend is running successfully."
    }


@router.get("/ready")
async def readiness_check():

    return {
        "status": "ready",
        "message": "BioAstra API is ready to receive requests."
    }


# ---------------- Health assessment ----------------

@router.get("/health/ml-status")
def get_ml_status():

    return ml_service.ml_status()


@router.get("/health/assessment")
def get_all_assessments():
    """Risk assessment of every astronaut (Crew Monitoring dashboard)."""

    return health_service.assess_all()


@router.get("/health/risk/{crew_id}")
def get_risk(crew_id: str):

    result = health_service.assess_crew(crew_id)

    if result is None:
        raise HTTPException(status_code=404, detail="Astronaut not found")

    return result


@router.get("/health/forecast/{crew_id}")
def get_forecast(crew_id: str):
    """Health forecast up to 48 h."""

    result = health_service.forecast_crew(crew_id)

    if result is None:
        raise HTTPException(status_code=404, detail="Astronaut not found")

    return result


@router.get("/health/anomalies")
def get_anomalies(
    crew_id: str | None = None,
    hours: int = Query(default=24, ge=1, le=72)
):

    return health_service.detect_anomalies(crew_id, hours)


@router.get("/health/cabin")
def get_cabin_status():

    result = health_service.cabin_status()

    if result is None:
        raise HTTPException(status_code=404, detail="No cabin data imported")

    return result