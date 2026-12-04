from fastapi import APIRouter

router = APIRouter(
    tags=["System Health"]
)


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