"""Génération, stockage et consultation des alertes de santé (alerts.json).

Chaque alerte embarque la contre-mesure proposée et, si publiée, le paquet DTN envoyé vers la Terre.
Gravité -> priorité DTN : CRITICAL -> CRITICAL ; HIGH/MEDIUM -> ADVISORY ; LOW -> ROUTINE.
"""
from __future__ import annotations

from app.core.config import settings
from app.integrations import dtn_client
from app.services import countermeasure_service as cms
from app.services import data_store, ml_service

PRIORITY_BY_SEVERITY = {"CRITICAL": "CRITICAL", "HIGH": "ADVISORY", "MEDIUM": "ADVISORY", "LOW": "ROUTINE"}


def _next_id(alerts: list[dict]) -> str:
    n = max((int(a["alert_id"].split("-")[1]) for a in alerts), default=0) + 1
    return f"ALT-{n:05d}"


def scan(as_of: float | None = None, crew_ids: list[str] | None = None, publish: bool = True) -> dict:
    alerts = data_store.load("alerts")
    created, assessments = [], []
    for a in data_store.astronauts():
        cid = a["crew_id"]
        if crew_ids and cid not in crew_ids:
            continue
        res = ml_service.assess(cid, as_of, with_forecast=False)
        if res is None:
            continue
        assessments.append({k: res[k] for k in ("crew_id", "as_of_day", "risk_score", "risk_level", "source")})
        for an in res["anomalies"]:
            dup = any(x["crew_id"] == cid and x["type"] == an["type"] and abs(res["as_of_day"] - x["mission_day"]) < settings.ALERT_DEDUP_DAYS
                      and x["status"] != "RESOLVED" for x in alerts)
            if dup:
                continue
            alert = {
                "alert_id": _next_id(alerts), "crew_id": cid, "crew_name": a["name"], "type": an["type"],
                "severity": an["severity"], "confidence": an["confidence"], "mission_day": res["as_of_day"],
                "timestamp": res["timestamp"], "risk_score": res["risk_score"], "explanation": an["explanation"],
                "signals": an["signals"], "source": res["source"], "status": "OPEN",
                "countermeasure": cms.propose(an["type"], an["severity"]), "dtn": None,
            }
            if publish:
                prio = PRIORITY_BY_SEVERITY.get(an["severity"], "ADVISORY")
                pkt = dtn_client.enqueue(cid, prio, kind="alert", ref=alert["alert_id"])
                alert["dtn"] = {"packet_id": pkt["packet_id"], "priority": prio}
            alerts.append(alert)
            created.append(alert)
    data_store.save("alerts", alerts)
    return {"created": created, "assessments": assessments}


def replay(from_day: float, to_day: float, step_hours: float = 6.0, publish: bool = False) -> dict:
    """Rejoue la mission pour peupler les alertes avec les données de test."""
    n, t = 0, from_day + step_hours / 24
    while t <= to_day + 1e-9:
        n += len(scan(t, publish=publish)["created"])
        t += step_hours / 24
    return {"alerts_created": n, "from_day": from_day, "to_day": to_day, "step_hours": step_hours}


def list_alerts(crew_id=None, severity=None, status=None, min_day=None, limit=200) -> list[dict]:
    out = [a for a in data_store.load("alerts")
           if (not crew_id or a["crew_id"] == crew_id) and (not severity or a["severity"] == severity)
           and (not status or a["status"] == status) and (min_day is None or a["mission_day"] >= min_day)]
    out.sort(key=lambda a: a["mission_day"], reverse=True)
    out = out[:limit]
    states = {r["packet_id"]: r["status"] for r in dtn_client.packets_status()}
    for a in out:  # statut DTN en direct
        if a.get("dtn"):
            a["dtn"] = dict(a["dtn"], status=states.get(a["dtn"]["packet_id"]))
    return out


def get_alert(alert_id: str) -> dict | None:
    return next((a for a in list_alerts(limit=10**6) if a["alert_id"] == alert_id), None)


def set_status(alert_id: str, status: str) -> dict | None:
    alerts = data_store.load("alerts")
    a = next((x for x in alerts if x["alert_id"] == alert_id), None)
    if a:
        a["status"] = status
        data_store.save("alerts", alerts)
    return a


def open_counts() -> dict[str, int]:
    out: dict[str, int] = {}
    for a in data_store.load("alerts"):
        if a["status"] == "OPEN":
            out[a["crew_id"]] = out.get(a["crew_id"], 0) + 1
    return out
