"""Configuration centrale du backend (valeurs surchargeables par variables d'environnement)."""
import os
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = APP_DIR.parent
DATA_DIR = APP_DIR / "data"
SEED_DIR = BACKEND_DIR / "seed"


class Settings:
    APP_NAME = "Crew Health Digital Twin - Backend"
    DISCLAIMER = "SIMULATED MISSION DECISION-SUPPORT ONLY - NOT FOR REAL CLINICAL USE."

    # --- Intégrations ---------------------------------------------------
    # Si vide : le backend utilise le modèle local de secours (règles + tendances).
    ML_SERVICE_URL = os.getenv("ML_SERVICE_URL", "").rstrip("/")
    ML_TIMEOUT_SEC = float(os.getenv("ML_TIMEOUT_SEC", "3"))
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*").split(",")

    # --- Sécurité (2 profils) --------------------------------------------
    AUTH_DISABLED = os.getenv("AUTH_DISABLED", "0") == "1"
    API_KEYS = {
        os.getenv("ONBOARD_API_KEY", "onboard-demo-key"): "onboard",        # Profil 1 : à bord
        os.getenv("EARTH_API_KEY", "earth-demo-key"): "earth_medical",      # Profil 2 : Terre
    }

    # --- Analyse santé ----------------------------------------------------
    BASELINE_DAYS = 5.0          # jours utilisés pour la ligne de base personnelle
    WINDOW_HOURS = 1.0           # fenêtre glissante (médiane) pour lisser les pics capteurs
    ALERT_DEDUP_DAYS = 1.0       # pas de doublon (même astronaute + même type) sur 1 jour de mission
    Z_ALERT = 2.5                # seuil d'écart robuste (z-score) pour déclarer un signal anormal
    SIGNAL_FLOORS = {"hr": 4.0, "hrv": 6.0, "temp": 0.12, "spo2": 0.4, "bp": 4.0}
    RADIATION_ALERT_USV_H = 50.0     # médiane cabine ~18.6 ; épisode de tempête ~107 (jours 14-15)
    RADIATION_HIGH_USV_H = 80.0
    SLEEP_DEBT_H = 6.5
    FEVER_C = 37.5
    RISK_WEIGHTS = {"hr": 0.5, "hrv": 0.6, "temp": 1.0, "spo2": 0.5, "bp": 0.3, "sleep": 0.5, "rad": 0.4}

    # --- DTN --------------------------------------------------------------
    DTN_DEFAULT_PROFILE = "MARS_22M"
    PRIORITY_RANK = {"CRITICAL": 0, "ADVISORY": 1, "ROUTINE": 2}


settings = Settings()
