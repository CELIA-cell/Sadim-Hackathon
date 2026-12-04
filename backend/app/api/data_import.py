from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.core.security import onboard_only
from app.services import alert_service, data_store, health_service
from app.core.config import BACKEND_DIR
import tempfile
import shutil
from pathlib import Path

router = APIRouter(prefix="/data", tags=["Import de données de test (profil 1)"], dependencies=[Depends(onboard_only)])


def _save_upload(up: UploadFile, tmpdir: Path) -> Path:
    p = tmpdir / (up.filename or "upload")
    with p.open("wb") as f:
        shutil.copyfileobj(up.file, f)
    return p


@router.get("/status", summary="Fichiers de données chargés")
def status():
    try:
        return {"loaded": True, "astronauts": [a["crew_id"] for a in data_store.astronauts()],
                "latest_mission_day": data_store.latest_mission_day(), "alerts": len(data_store.load("alerts"))}
    except data_store.DataNotLoaded as e:
        return {"loaded": False, "detail": str(e)}


@router.post("/import-test", summary="Importe les données de test (CSV/JSON du dossier seed/, ou fichiers envoyés) et régénère les alertes")
def import_test(biometrics: Optional[UploadFile] = File(None), cabin: Optional[UploadFile] = File(None),
                dtn_log: Optional[UploadFile] = File(None), countermeasures: Optional[UploadFile] = File(None),
                generate_alerts: bool = True):
    seed = BACKEND_DIR / "seed"
    try:
        with tempfile.TemporaryDirectory() as tmp:
            tmpdir = Path(tmp)
            paths = [
                _save_upload(biometrics, tmpdir) if biometrics else seed / "crew_biometrics_30240.csv",
                _save_upload(cabin, tmpdir) if cabin else seed / "cabin_environment_6048.csv",
                _save_upload(dtn_log, tmpdir) if dtn_log else seed / "dtn_historical_packet_log_5500.csv",
                _save_upload(countermeasures, tmpdir) if countermeasures else seed / "countermeasures_inventory_and_links.json",
            ]
            report = data_store.import_from_files(*paths)
    except FileNotFoundError as e:
        raise HTTPException(400, f"Fichier de données introuvable : {e}")
    except Exception as e:  # CSV mal formé, colonnes manquantes...
        raise HTTPException(422, f"Import impossible : {e}")
    health_service.clear_cache()
    if generate_alerts:
        report["demo_alerts"] = alert_service.replay(0, data_store.latest_mission_day(), 6, publish=False)
    return report
