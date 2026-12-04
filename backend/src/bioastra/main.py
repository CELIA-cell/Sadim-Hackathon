from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from bioastra.database.connection import initialize_database_settings
from bioastra.database.schema import create_schema

from bioastra.api.crew import router as crew_router
from bioastra.api.health import router as health_router


@asynccontextmanager
async def lifespan(app: FastAPI):

    initialize_database_settings()
    create_schema()

    yield


app = FastAPI(
    title="BioAstra API",
    description="Autonomous Astronaut Health Monitoring System",
    version="1.0.0",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


app.include_router(
    health_router,
    prefix="/api"
)

app.include_router(
    crew_router,
    prefix="/api"
)


@app.get("/")
def root():

    return {
        "application": "BioAstra",
        "status": "online",
        "message": "Backend running successfully"
    }