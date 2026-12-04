"""Simulation de scénarios critiques (profil 1) : "et si ?" sans modifier l'état réel.

Pour chaque scénario on part de l'état courant de l'équipage, on injecte la perturbation, on relance la
détection d'anomalies, on propose les contre-mesures autorisées, on projette la consommation des stocks
et on simule l'envoi des alertes vers la Terre (file DTN à priorités).
"""
from __future__ import annotations

import copy

from app.integrations import dtn_client
from app.services import alert_service, data_store
from app.services import countermeasure_service as cms
from app.services import health_service as hs
from app.services import ml_service

SCENARIOS = {
    "RADIATION_STORM": {"label": "Tempête de particules solaires", "description": "Débit de dose cabine fortement augmenté pendant la durée choisie (équipage entier par défaut)."},
    "INFECTION_OUTBREAK": {"label": "Début d'infection / inflammation", "description": "Fièvre, FC en hausse, HRV et SpO2 en baisse chez les astronautes ciblés."},
    "DEHYDRATION_EVENT": {"label": "Dérive de déshydratation", "description": "FC en hausse et HRV en baisse sans fièvre."},
    "SLEEP_DISRUPTION": {"label": "Perturbation du sommeil", "description": "Forte dette de sommeil (5 h sur 24 h) chez les astronautes ciblés."},
    "COMMS_BLACKOUT": {"label": "Conjonction solaire (blackout)", "description": "Lien Terre coupé pendant la durée choisie ; une alerte critique est émise 1 h après le début."},
}
MULTI_CREW = {"RADIATION_STORM"}


def list_scenarios() -> list[dict]:
    return [{"scenario": k, **v} for k, v in SCENARIOS.items()]


def _perturb(scenario: str, snap: dict, severity: float, duration_h: float) -> dict:
    v, cabin = dict(snap["vitals"]), dict(snap["cabin"])
    if scenario == "RADIATION_STORM":
        cabin["radiation_usv_hr"] = 120.0 * severity
        v["cumulative_rad_msv"] = round(v["cumulative_rad_msv"] + cabin["radiation_usv_hr"] * duration_h / 1000, 3)
    elif scenario == "INFECTION_OUTBREAK":
        v["core_temp_c"] += 1.3 * severity
        v["heart_rate_bpm"] += 22 * severity
        v["hrv_rmssd_ms"] = (v["hrv_rmssd_ms"] or 60.0) * (1 - 0.45 * severity)
        v["spo2_pct"] -= 1.8 * severity
        v["bp_systolic_mmhg"] += 12 * severity
    elif scenario == "DEHYDRATION_EVENT":
        v["heart_rate_bpm"] += 18 * severity
        v["hrv_rmssd_ms"] = (v["hrv_rmssd_ms"] or 60.0) * (1 - 0.35 * severity)
        v["core_temp_c"] += 0.15 * severity
    elif scenario == "SLEEP_DISRUPTION":
        v["sleep_hours_last_24h"] = round(7.6 - 2.6 * severity, 2)
    return {"vitals": v, "cabin": cabin}


def run(scenario: str, crew_ids: list[str] | None = None, duration_hours: float = 24.0, severity: float = 1.0,
        dtn_profile: str = "MARS_22M", rate_multiplier: float = 1.0, seed: int = 42, as_of_day: float | None = None) -> dict:
    if scenario not in SCENARIOS:
        raise KeyError(scenario)
    astros = data_store.astronauts()
    targets = crew_ids or ([a["crew_id"] for a in astros] if scenario in MULTI_CREW else [astros[0]["crew_id"]])
    if scenario == "COMMS_BLACKOUT":
        targets = crew_ids or [astros[0]["crew_id"]]
    stock = copy.deepcopy(data_store.load("inventory")["shipboard_inventory"])
    before_stock = dict(stock)
    affected, events = [], []

    for cid in targets:
        snap = hs.snapshot(cid, as_of_day)
        if snap is None:
            continue
        base_score = ml_service.risk_from_z(snap["z"], snap["cabin"]["radiation_usv_hr"])
        pert = _perturb(scenario, snap, severity, duration_hours) if scenario != "COMMS_BLACKOUT" else {"vitals": snap["vitals"], "cabin": snap["cabin"]}
        z = hs.z_from_vitals(cid, pert["vitals"], snap["hod"])
        score = ml_service.risk_from_z(z, pert["cabin"]["radiation_usv_hr"])
        anomalies = ml_service.detect(pert["vitals"], z, pert["cabin"])
        if scenario == "COMMS_BLACKOUT":  # un événement médical survient pendant le blackout
            anomalies = [{"type": "Critical_Multivariate_Drift", "severity": "CRITICAL", "confidence": 0.9, "signals": {},
                          "explanation": "Événement médical critique survenu pendant le blackout (injecté par le scénario)."}]
            score = max(score, 85.0)
        props = []
        for an in anomalies:
            p = cms.propose(an["type"], an["severity"], stock_override=stock)
            if p and p["feasible"] and p["required_resource"]:
                stock[p["required_resource"]] -= p["units_required"]  # projection de consommation
            props.append({"anomaly": an["type"], "severity": an["severity"], "explanation": an["explanation"], "countermeasure": p})
            events.append({"crew_id": cid, "severity": an["severity"], "type": an["type"]})
        affected.append({"crew_id": cid, "risk_before": base_score, "risk_after": score, "risk_level_after": ml_service.risk_level(score),
                         "anomalies": props})

    projection = {r: {"before": before_stock[r], "after": stock[r], "consumed": before_stock[r] - stock[r]} for r in stock}
    shortfalls = [p["countermeasure"]["warning"] for a in affected for p in a["anomalies"] if p["countermeasure"] and not p["countermeasure"]["feasible"]]

    # ----- DTN : alertes du scénario + trafic de fond sur la durée
    duration_s = duration_hours * 3600
    outages = [[0.0, duration_s]] if scenario == "COMMS_BLACKOUT" else None
    pm = dtn_client.profiles()
    schedule = dtn_client.build_schedule(dtn_profile, outages, pm)
    pkts = dtn_client.generate_traffic(duration_s, rate_multiplier, seed)
    for i, ev in enumerate(events):
        prio = alert_service.PRIORITY_BY_SEVERITY.get(ev["severity"], "ADVISORY")
        t = 3600.0 if scenario == "COMMS_BLACKOUT" else 60.0 * (i + 1)
        pkts.append({"packet_id": f"EVT-{i:03d}", "created_t": t, "crew_id": ev["crew_id"], "priority": prio,
                     "payload_bytes": dtn_client.PAYLOAD_BY_PRIORITY[prio], "kind": "alert"})
    horizon = duration_s + 6 * 3600 if outages else duration_s + 7200
    res = dtn_client.run_engine(pkts, schedule, until=horizon, policy="priority", pm=pm)
    res_fifo = dtn_client.run_engine(pkts, schedule, until=horizon, policy="fifo", pm=pm)
    alert_pk = [r for r in res if r["kind"] == "alert"]
    first_crit = min((r["arrival_t"] for r in alert_pk if r["priority"] == "CRITICAL" and r["arrival_t"] is not None), default=None)
    dtn_out = {
        "profile": dtn_profile, "outages_s": outages, "packets_simulated": len(res), "alert_packets": alert_pk,
        "first_critical_alert_received_on_earth_s": first_crit,
        "metrics_priority_policy": dtn_client.metrics(res), "metrics_fifo_policy": dtn_client.metrics(res_fifo),
    }

    recs = []
    if any(a["risk_after"] >= 75 for a in affected):
        recs.append("Risque CRITICAL : valider les contre-mesures proposées et alerter la Terre en priorité.")
    if shortfalls:
        recs.append("Rupture de stock projetée : " + " ".join(shortfalls))
    if scenario == "COMMS_BLACKOUT":
        recs.append("Lien coupé : décisions médicales autonomes à bord ; les alertes partiront par priorité dès la reprise du lien.")
    if not recs:
        recs.append("Aucune action critique requise pour ce scénario.")

    return {"scenario": scenario, **SCENARIOS[scenario], "parameters": {"crew_ids": targets, "duration_hours": duration_hours, "severity": severity,
            "dtn_profile": dtn_profile, "as_of_day": as_of_day}, "affected": affected, "inventory_projection": projection, "recommendations": recs, "dtn": dtn_out,
            "note": "Simulation : aucun état réel (alertes, stocks, file DTN) n'est modifié."}


# --------------------------------------------------------------------------- simulation de file DTN (profil Terre + bord)
def simulate_queue(duration_hours: float = 12.0, profile_id: str = "MARS_22M", rate_multiplier: float = 1.0, loss_rate: float = 0.04,
                   outages_h: list[list[float]] | None = None, custom_profile: dict | None = None, extra_packets: list[dict] | None = None,
                   drain_hours: float = 6.0, seed: int = 42, max_packets: int = 6000) -> dict:
    """Simule l'envoi d'un trafic (statistiques du journal historique) avec priorités, et le compare à une file FIFO."""
    pm = dtn_client.profiles()
    pid = profile_id
    if custom_profile:
        pm = dict(pm)
        pm["CUSTOM"] = {"profile_id": "CUSTOM", "label": "Lien personnalisé", **custom_profile}
        pid = "CUSTOM"
    if pid not in pm:
        raise KeyError(pid)
    duration_s = duration_hours * 3600
    schedule = dtn_client.build_schedule(pid, [[a * 3600, b * 3600] for a, b in (outages_h or [])], pm)
    pkts = dtn_client.generate_traffic(duration_s, rate_multiplier, seed)
    for i, e in enumerate(extra_packets or []):
        pr = e["priority"]
        pkts.append({"packet_id": f"USR-{i:03d}", "created_t": float(e.get("at_hour", 0)) * 3600, "crew_id": e.get("crew_id", "AST-01"),
                     "priority": pr, "payload_bytes": int(e.get("payload_bytes") or dtn_client.PAYLOAD_BY_PRIORITY[pr]), "kind": "user"})
    if len(pkts) > max_packets:
        raise ValueError(f"Trop de paquets ({len(pkts)} > {max_packets}) : réduisez la durée ou rate_multiplier.")
    until = duration_s + drain_hours * 3600
    res = dtn_client.run_engine(pkts, schedule, until, policy="priority", loss_rate=loss_rate, seed=seed, pm=pm)
    fifo = dtn_client.run_engine(pkts, schedule, until, policy="fifo", loss_rate=loss_rate, seed=seed, pm=pm)
    m_p, m_f = dtn_client.metrics(res), dtn_client.metrics(fifo)
    gain = {}
    for pr in dtn_client.RANK:
        a, b = m_p["by_priority"][pr]["mean_wait_s"], m_f["by_priority"][pr]["mean_wait_s"]
        gain[pr] = None if a is None or b is None else round(b - a, 2)  # >0 : la priorité fait gagner du temps d'attente
    step = max(until / 48, 60.0)
    timeline = []
    for k in range(49):
        t = k * step
        waiting = [r for r in res if r["created_t"] <= t and (r["tx_start_t"] is None or r["tx_start_t"] > t)]
        timeline.append({"t_s": round(t), "queue_length": len(waiting),
                         "critical_waiting": sum(1 for r in waiting if r["priority"] == "CRITICAL")})
    shown = [r for r in res if r["priority"] != "ROUTINE" or r["kind"] != "synthetic"][:300]
    return {"profile": pm[pid], "schedule": schedule, "loss_rate": loss_rate, "packets_total": len(res),
            "metrics_priority_policy": m_p, "metrics_fifo_policy": m_f, "mean_wait_gain_s_vs_fifo": gain,
            "queue_timeline": timeline, "packets": shown}
