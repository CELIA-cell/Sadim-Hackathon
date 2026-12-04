"""Tests de la logique métier (sans FastAPI) : pytest tests/test_services.py"""
import pytest

from app.integrations import dtn_client
from app.services import alert_service, countermeasure_service as cms, crew_service, data_store, health_service, ml_service, simulation_service


@pytest.fixture(scope="module", autouse=True)
def seed():
    data_store.import_default_seed()
    health_service.clear_cache()
    yield
    data_store.import_default_seed()


def test_import_report():
    assert [a["crew_id"] for a in data_store.astronauts()] == [f"AST-0{i}" for i in range(1, 6)]
    assert data_store.latest_mission_day() == pytest.approx(20.997)


def test_healthy_crew_is_low_risk_and_ast02_drifts():
    assert ml_service.assess("AST-01", 10, False)["risk_level"] == "LOW"
    assert ml_service.assess("AST-02", 20.9, False)["risk_level"] == "CRITICAL"
    types = {a["type"] for a in ml_service.assess("AST-02", 20.9, False)["anomalies"]}
    assert "Critical_Multivariate_Drift" in types


def test_radiation_episode_detected_for_everyone():
    for c in ("AST-01", "AST-03"):
        assert any(a["type"] == "Elevated_Radiation_Exposure" for a in ml_service.assess(c, 14.6, False)["anomalies"])


def test_forecast_48h():
    f = ml_service.assess("AST-02", 20.0)["forecast"]
    assert [p["hours_ahead"] for p in f] == [6, 12, 18, 24, 30, 36, 42, 48]


def test_countermeasure_validation_consumes_stock():
    cms.reset_inventory()
    alert_service.scan(20.9, crew_ids=["AST-02"], publish=True)
    a = next(x for x in alert_service.list_alerts() if x["countermeasure"]["action_id"] == "CM-05")
    cms.decide(a["alert_id"], True, "Dr. Test")
    assert data_store.load("inventory")["shipboard_inventory"]["antimicrobial_courses"] == 1
    with pytest.raises(cms.InvalidState):
        cms.decide(a["alert_id"], True, "Dr. Test")


def test_dtn_priority_and_blackout():
    dtn_client.reset()
    dtn_client.set_profile("SOLAR_BLACKOUT")
    p = dtn_client.enqueue("AST-01", "CRITICAL")
    dtn_client.advance(600)
    assert dtn_client.status_of(p["packet_id"]) == "QUEUED"
    dtn_client.set_profile("MARS_22M")
    dtn_client.advance(1500)
    assert dtn_client.status_of(p["packet_id"]) in ("DELIVERED", "ACKNOWLEDGED")
    dtn_client.reset()


def test_queue_simulation_priority_beats_fifo():
    r = simulation_service.simulate_queue(6, rate_multiplier=60, custom_profile={"one_way_light_time_sec": 1320, "bandwidth_kbps": 4})
    assert r["mean_wait_gain_s_vs_fifo"]["CRITICAL"] > 5


def test_scenarios_do_not_mutate_state():
    before = dict(data_store.load("inventory")["shipboard_inventory"])
    r = simulation_service.run("RADIATION_STORM", as_of_day=10)
    assert r["inventory_projection"]["radioprotectant_doses"]["consumed"] == 5
    assert data_store.load("inventory")["shipboard_inventory"] == before


def test_history_and_daily_report():
    assert crew_service.history("AST-02", 15, 20)["trends"]["core_temp_slope_per_day"] > 0
    assert len(crew_service.earth_daily_reports(20)["reports"]) == 5
