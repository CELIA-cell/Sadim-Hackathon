"""Point d'entrée FastAPI.  Lancer :  uvicorn app.main:app --reload --port 8000   (docs : /docs)"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import countermeasures, crew, data_import, dtn, earth, health, inventory, simulation
from app.core.config import settings
from app.integrations import ml_client
from app.services import data_store, health_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Tant que la base de données n'est pas livrée : si app/data est vide, on importe les données de test (seed/).
    try:
        data_store.astronauts()
    except data_store.DataNotLoaded:
        data_store.import_default_seed()
        health_service.clear_cache()
    yield


app = FastAPI(title=settings.APP_NAME, version="1.0.0", description=settings.DISCLAIMER, lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])

for r in (crew, health, countermeasures, inventory, simulation, dtn, earth, data_import):
    app.include_router(r.router, prefix="/api")


@app.exception_handler(data_store.DataNotLoaded)
async def data_not_loaded(_, exc):
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.get("/", tags=["Système"])
def root():
    return {"service": settings.APP_NAME, "disclaimer": settings.DISCLAIMER, "docs": "/docs",
            "ml_service": settings.ML_SERVICE_URL or "local_baseline (aucun service ML configuré)",
            "auth": "désactivée" if settings.AUTH_DISABLED else "en-tête X-API-Key requis"}


@app.get("/api/system/health", tags=["Système"])
def system_health():
    try:
        loaded = bool(data_store.astronauts())
    except data_store.DataNotLoaded:
        loaded = False
    return {"status": "ok", "data_loaded": loaded, "ml_configured": ml_client.is_configured()}
