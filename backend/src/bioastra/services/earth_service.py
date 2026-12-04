import math

import pandas as pd

from bioastra.repositories import (
    alert_repository,
    crew_repository,
    health_repository,
    live_dtn_repository,
)
from bioastra.services import health_service, ml_service


def _num(value, digits=2):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return round(value, digits) if math.isfinite(value) else None


def daily_report(crew_id=None):
    crew_ids = [crew_id] if crew_id else health_repository.get_crew_ids()
    reports = []

    for cid in crew_ids:
        crew = crew_repository.get_crew_by_id(cid)
        if crew is None:
            continue

        rows = health_repository.get_joined_history(cid, 288)  # last 24 h
        if not rows:
            continue

        df = pd.DataFrame(rows)
        averages = {
            column: _num(pd.to_numeric(df[column], errors="coerce").mean())
            for column in ml_service.TARGETS
        }

        assessment = health_service.assess_crew(cid)
        open_alerts = alert_repository.list_alerts(status="OPEN", crew_id=cid)
        last = rows[-1]

        reports.append({
            "crew_id": cid,
            "crew_name": crew["crew_name"],
            "as_of": last["timestamp_utc"],
            "triage": assessment["triage"],
            "score": assessment["score"],
            "averages_last_24h": averages,
            "sleep_hours_last_24h": _num(last["sleep_hours_last_24h"]),
            "exercise_min_last_24h": _num(last["exercise_min_last_24h"], 0),
            "cumulative_rad_msv": _num(last["cumulative_rad_msv"], 3),
            "open_alerts": len(open_alerts),
        })

    return {"total_crew": len(reports), "reports": reports,
            "disclaimer": health_service.DISCLAIMER}


def emergencies():
    alerts = alert_repository.list_alerts(status="OPEN", level="CRITICAL")
    items = []

    for alert in alerts:
        message = None
        if alert["dtn_message_id"]:
            message = live_dtn_repository.get_live_message(alert["dtn_message_id"])

        items.append({
            "alert": alert,
            "dtn_status": message["status"] if message else "NOT_QUEUED",
            "dtn_message_id": alert["dtn_message_id"],
        })

    return {"total_emergencies": len(items), "emergencies": items}