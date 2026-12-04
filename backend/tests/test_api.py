"""Tests de l'API (nécessite fastapi + httpx) : pytest tests/test_api.py"""
import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

ONBOARD = {"X-API-Key": "onboard-demo-key"}
EARTH = {"X-API-Key": "earth-demo-key"}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        c.post("/api/data/import-test", headers=ONBOARD)
        yield c


def test_auth(client):
    assert client.get("/api/crew").status_code == 401
    assert client.get("/api/crew", headers=EARTH).status_code == 403
    assert client.get("/api/earth/daily-reports", headers=ONBOARD).status_code == 403


def test_profile1_endpoints(client):
    assert len(client.get("/api/crew", headers=ONBOARD).json()) == 5
    assert client.get("/api/crew/AST-02/history", headers=ONBOARD).status_code == 200
    assert client.get("/api/health/forecast/AST-02", headers=ONBOARD).json()["forecast"]
    assert client.get("/api/inventory", headers=ONBOARD).status_code == 200
    r = client.post("/api/simulation/run", headers=ONBOARD, json={"scenario": "RADIATION_STORM", "as_of_day": 10})
    assert r.status_code == 200


def test_profile2_endpoints(client):
    assert len(client.get("/api/earth/daily-reports", headers=EARTH).json()["reports"]) == 5
    assert isinstance(client.get("/api/earth/emergencies", headers=EARTH).json(), list)
    r = client.post("/api/dtn/simulate", headers=EARTH, json={"duration_hours": 6, "rate_multiplier": 30,
                    "custom_profile": {"one_way_light_time_sec": 1320, "bandwidth_kbps": 4}})
    assert r.status_code == 200 and "metrics_fifo_policy" in r.json()
