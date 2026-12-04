from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# Même calcul que BACKEND_ROOT / PROJECT_ROOT dans bioastra/database/connection.py,
# recalculé ici pour éviter tout import circulaire.
# Racine attendue : Sadim-Hackathon/
_BACKEND_ROOT = Path(__file__).resolve().parents[3]
_PROJECT_ROOT = _BACKEND_ROOT.parent


class Settings(BaseSettings):
    APP_NAME: str = "BioAstra API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    API_PREFIX: str = "/api"
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    FRONTEND_URL: str = "http://localhost:5173"

    # Conservé pour compatibilité ; l'évaluation passe désormais en direct par engine/temporal.py
    ML_SERVICE_URL: str = "http://127.0.0.1:8001"

    # Dossier contenant temporal.py (et biometrics.py, outlook.py, episode_detector.py)
    # à la racine du dépôt Sadim-Hackathon : Sadim-Hackathon/engine
    ML_ENGINE_DIR: Path = _PROJECT_ROOT / "engine"

    # Modèle gelé situé à Sadim-Hackathon/data/temporal_model.json
    ML_MODEL_PATH: Path = _PROJECT_ROOT / "data" / "temporal_model.json"

    DATABASE_URL: str = "sqlite+aiosqlite:///./bioastra.db"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()