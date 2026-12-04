"""Contre-mesures autorisées, vérification des stocks et validation par l'équipage / le médecin de bord.

Seules les 5 contre-mesures du fichier countermeasures_inventory_and_links.json sont proposées
(lien "indication" de la contre-mesure = type d'anomalie détectée). Aucune action hors liste.
"""
from __future__ import annotations

from datetime import datetime, timezone

from app.services import data_store


class InsufficientStock(Exception):
    pass


class NotFound(Exception):
    pass


class InvalidState(Exception):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def catalogue() -> list[dict]:
    return data_store.load("inventory")["permitted_countermeasures"]


def for_indication(indication: str) -> dict | None:
    return next((c for c in catalogue() if c["indication"] == indication), None)


def inventory_view() -> dict:
    inv = data_store.load("inventory")
    stock, init = inv["shipboard_inventory"], inv["initial_inventory"]
    items = []
    for res, qty in stock.items():
        uses = []
        for c in inv["permitted_countermeasures"]:
            if c["required_resource"] == res:
                uses.append({"action_id": c["action_id"], "name": c["name"], "units_per_use": c["units_per_use"],
                             "uses_remaining": qty // c["units_per_use"]})
        pct = round(100 * qty / init[res], 1) if init.get(res) else None
        items.append({"resource": res, "available": qty, "initial": init.get(res), "percent_remaining": pct,
                      "level": "LOW" if pct is not None and pct <= 34 else "OK", "countermeasure_uses": uses})
    return {"items": items, "consumption_log": inv["consumption_log"][-50:],
            "countermeasures": [dict(c, stock=stock.get(c["required_resource"]) if c["required_resource"] else None) for c in inv["permitted_countermeasures"]]}


def propose(indication: str, severity: str, stock_override: dict | None = None) -> dict | None:
    cm = for_indication(indication)
    if cm is None:
        return None
    stock = stock_override if stock_override is not None else data_store.load("inventory")["shipboard_inventory"]
    res, units = cm["required_resource"], cm["units_per_use"]
    available = stock.get(res) if res else None
    feasible = res is None or (available or 0) >= units
    return {
        "action_id": cm["action_id"], "name": cm["name"], "indication": indication,
        "required_resource": res, "units_required": units, "stock_available": available,
        "feasible": feasible, "status": "PROPOSED",
        # le traitement antimicrobien est limité (2 cures) : décision à confirmer avec la Terre quand le lien le permet
        "requires_earth_confirmation": cm["action_id"] == "CM-05",
        "warning": None if feasible else f"Stock insuffisant de {res} ({available} disponible, {units} requis).",
        "proposed_at": _now(),
    }


def decide(alert_id: str, approved: bool, validated_by: str, note: str | None = None) -> dict:
    alerts = data_store.load("alerts")
    alert = next((a for a in alerts if a["alert_id"] == alert_id), None)
    if alert is None or not alert.get("countermeasure"):
        raise NotFound(alert_id)
    cm = alert["countermeasure"]
    if cm["status"] != "PROPOSED":
        raise InvalidState(f"Contre-mesure déjà {cm['status']}.")
    if approved:
        res, units = cm["required_resource"], cm["units_required"]
        if res:
            inv = data_store.load("inventory")
            if inv["shipboard_inventory"].get(res, 0) < units:
                raise InsufficientStock(f"Stock insuffisant de {res}.")
            inv["shipboard_inventory"][res] -= units
            inv["consumption_log"].append({"at": _now(), "alert_id": alert_id, "action_id": cm["action_id"],
                                           "resource": res, "units": units, "by": validated_by})
            data_store.save("inventory", inv)
        cm["status"] = "VALIDATED"
        alert["status"] = "ACKNOWLEDGED"
    else:
        cm["status"] = "REJECTED"
    cm.update(decided_by=validated_by, decided_at=_now(), note=note)
    data_store.save("alerts", alerts)
    return alert


def reset_inventory() -> dict:
    inv = data_store.load("inventory")
    inv["shipboard_inventory"] = dict(inv["initial_inventory"])
    inv["consumption_log"] = []
    data_store.save("inventory", inv)
    return inventory_view()
