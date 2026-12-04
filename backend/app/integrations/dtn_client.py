"""Simulateur DTN (Delay/Disruption-Tolerant Networking) : file d'attente à priorités sur un lien spatial.

Modèle : un seul émetteur. À chaque instant, parmi les paquets prêts, on émet le plus prioritaire
(CRITICAL > ADVISORY > ROUTINE, puis le plus ancien). Temps d'émission = octets*8 / débit.
Arrivée sur Terre = fin d'émission + délai lumière aller ; accusé de réception = +1 aller de plus.
Si le débit est 0 (SOLAR_BLACKOUT) rien ne part : les paquets s'accumulent puis repartent par priorité.
Perte optionnelle : retransmission après un timeout égal au RTT (comme le champ retransmit_count du journal).
Les profils (LEO_LINK, MARS_22M, SOLAR_BLACKOUT) viennent de inventory.json (countermeasures_inventory_and_links.json).
Temps = secondes sur l'horloge du lien (t=0 au début de la simulation).
"""
from __future__ import annotations

import random
import statistics
from typing import Iterable

from app.core.config import settings
from app.services import data_store

RANK = settings.PRIORITY_RANK
PAYLOAD_BY_PRIORITY = {"CRITICAL": 2258, "ADVISORY": 2214, "ROUTINE": 2160}  # moyennes du journal historique (octets)


def profiles() -> dict[str, dict]:
    return {p["profile_id"]: p for p in data_store.load("inventory")["dtn_mission_profiles"]}


def _profile_at(schedule, t, pm):
    cur = schedule[0][1]
    for ts, pid in schedule:
        if ts <= t:
            cur = pid
        else:
            break
    return pm[cur]


def _next_change(schedule, t):
    for ts, _ in schedule:
        if ts > t:
            return ts
    return None


def run_engine(packets: Iterable[dict], schedule: list, until: float, status_at: float | None = None,
               policy: str = "priority", loss_rate: float = 0.0, seed: int = 42, pm: dict | None = None) -> list[dict]:
    """Simule la file. `packets`: dicts {packet_id, created_t, priority, payload_bytes, crew_id, ...}.
    `schedule`: [[t, profile_id], ...] triée. Retourne un dict par paquet avec temps et statut."""
    pm = pm or profiles()
    status_at = until if status_at is None else status_at
    rng = random.Random(seed)
    schedule = sorted(schedule, key=lambda s: s[0])
    pending = [dict(p, ready_t=p["created_t"], retransmit_count=0, first_tx_t=None, tx_start_t=None,
                    tx_end_t=None, arrival_t=None, ack_t=None) for p in sorted(packets, key=lambda p: p["created_t"])]
    done: list[dict] = []
    now, guard = 0.0, 0
    while pending and guard < 500000:
        guard += 1
        if now > until:
            break
        ready = [p for p in pending if p["ready_t"] <= now]
        if not ready:
            nxt = min(p["ready_t"] for p in pending)
            if nxt > until:
                break
            now = nxt
            continue
        prof = _profile_at(schedule, now, pm)
        if prof["bandwidth_kbps"] <= 0:  # blackout : on attend le prochain changement de profil
            nc = _next_change(schedule, now)
            if nc is None or nc > until:
                break
            now = nc
            continue
        if policy == "fifo":
            pick = min(ready, key=lambda p: (p["created_t"], p["packet_id"]))
        else:
            pick = min(ready, key=lambda p: (RANK[p["priority"]], p["created_t"], p["packet_id"]))
        tx = pick["payload_bytes"] * 8 / (prof["bandwidth_kbps"] * 1000)
        start, end = now, now + tx
        now = end
        owlt = prof["one_way_light_time_sec"]
        if pick["first_tx_t"] is None:
            pick["first_tx_t"] = start
        if loss_rate > 0 and pick["retransmit_count"] < 5 and rng.random() < loss_rate:
            pick["retransmit_count"] += 1
            pick["ready_t"] = end + 2 * owlt  # timeout = RTT, puis ré-émission
            continue
        pick.update(tx_start_t=start, tx_end_t=end, arrival_t=end + owlt, ack_t=end + 2 * owlt)
        pending.remove(pick)
        done.append(pick)

    out = []
    for p in done:
        if p["ack_t"] <= status_at:
            st = "ACKNOWLEDGED"
        elif p["arrival_t"] <= status_at:
            st = "DELIVERED"
        elif p["tx_end_t"] <= status_at:
            st = "IN_FLIGHT"
        elif p["tx_start_t"] <= status_at:
            st = "TRANSMITTING"
        else:
            st = "QUEUED"
        out.append(_finalize(p, st))
    for p in pending:
        out.append(_finalize(p, "QUEUED" if p["created_t"] <= status_at else "SCHEDULED"))
    return sorted(out, key=lambda p: (p["created_t"], p["packet_id"]))


def _finalize(p: dict, status: str) -> dict:
    q = {k: v for k, v in p.items() if k != "ready_t"}
    q["status"] = status
    q["wait_s"] = None if p["first_tx_t"] is None else round(p["first_tx_t"] - p["created_t"], 2)
    q["delivery_latency_s"] = None if p["arrival_t"] is None else round(p["arrival_t"] - p["created_t"], 2)
    return {k: (round(v, 2) if isinstance(v, float) else v) for k, v in q.items()}


def metrics(results: list[dict]) -> dict:
    out: dict = {"total": len(results), "by_status": {}, "by_priority": {}}
    for r in results:
        out["by_status"][r["status"]] = out["by_status"].get(r["status"], 0) + 1
    for prio in RANK:
        sub = [r for r in results if r["priority"] == prio]
        waits = [r["wait_s"] for r in sub if r["wait_s"] is not None]
        lat = [r["delivery_latency_s"] for r in sub if r["delivery_latency_s"] is not None]
        out["by_priority"][prio] = {
            "count": len(sub),
            "still_queued": sum(1 for r in sub if r["status"] in ("QUEUED", "SCHEDULED")),
            "retransmissions": sum(r["retransmit_count"] for r in sub),
            "mean_wait_s": round(statistics.mean(waits), 2) if waits else None,
            "max_wait_s": round(max(waits), 2) if waits else None,
            "mean_delivery_latency_s": round(statistics.mean(lat), 2) if lat else None,
            "max_delivery_latency_s": round(max(lat), 2) if lat else None,
        }
    return out


# --------------------------------------------------------------------------- trafic synthétique
def historical_stats() -> dict:
    log = data_store.load("dtn_log")
    n = len(log)
    by_p: dict[str, list[dict]] = {}
    for r in log:
        by_p.setdefault(r["priority"], []).append(r)
    span_s = max(r["created_t"] for r in log) - min(r["created_t"] for r in log)
    return {
        "packets": n,
        "span_days": round(span_s / 86400, 2),
        "mean_interval_s": round(span_s / max(n - 1, 1), 1),
        "priority_mix": {k: round(len(v) / n, 4) for k, v in by_p.items()},
        "mean_payload_bytes": {k: round(statistics.mean(x["payload_bytes"] for x in v)) for k, v in by_p.items()},
        "mean_retransmit_count": {k: round(statistics.mean(x["retransmit_count"] for x in v), 3) for k, v in by_p.items()},
        "retransmit_rate": round(sum(1 for r in log if r["retransmit_count"] > 0) / n, 4),
        "still_queued_in_log": sum(1 for r in log if r["status"] == "QUEUED"),
    }


def generate_traffic(duration_s: float, rate_multiplier: float = 1.0, seed: int = 42, start_id: int = 900000,
                     t_offset: float = 0.0) -> list[dict]:
    """Trafic aléatoire avec la même distribution (priorités, tailles, intervalle moyen) que le journal historique."""
    log = data_store.load("dtn_log")
    stats = historical_stats()
    rng = random.Random(seed)
    interval = stats["mean_interval_s"] / max(rate_multiplier, 1e-6)
    prios = list(stats["priority_mix"])
    weights = [stats["priority_mix"][p] for p in prios]
    sizes = {p: [r["payload_bytes"] for r in log if r["priority"] == p] for p in prios}
    sources = sorted({r["crew_id"] for r in log})
    t, i, out = 0.0, 0, []
    while True:
        t += rng.expovariate(1.0 / interval)
        if t > duration_s:
            break
        pr = rng.choices(prios, weights)[0]
        out.append({"packet_id": f"SIM-{start_id + i}", "created_t": round(t_offset + t, 2), "crew_id": rng.choice(sources),
                    "priority": pr, "payload_bytes": rng.choice(sizes[pr]), "kind": "synthetic"})
        i += 1
    return out


def build_schedule(base_profile: str, outages: list[list[float]] | None = None, pm: dict | None = None) -> list:
    pm = pm or profiles()
    sched = [[0.0, base_profile]]
    for a, b in sorted(outages or []):
        sched.append([float(a), "SOLAR_BLACKOUT"])
        sched.append([float(b), base_profile])
    return sched


# --------------------------------------------------------------------------- lien "live" (état persistant)
def _state() -> dict:
    return data_store.load("dtn_state", {"now": 0.0, "schedule": [[0.0, settings.DTN_DEFAULT_PROFILE]], "packets": [], "next_id": 200000})


def current_profile_id() -> str:
    return _state()["schedule"][-1][1]


def enqueue(crew_id: str, priority: str, payload_bytes: int | None = None, kind: str = "message", ref: str | None = None) -> dict:
    st = _state()
    pkt = {"packet_id": f"PKT-{st['next_id']}", "created_t": st["now"], "crew_id": crew_id, "priority": priority,
           "payload_bytes": int(payload_bytes or PAYLOAD_BY_PRIORITY[priority]), "kind": kind, "ref": ref}
    st["next_id"] += 1
    st["packets"].append(pkt)
    data_store.save("dtn_state", st)
    return pkt


def advance(seconds: float) -> dict:
    st = _state()
    st["now"] = round(st["now"] + max(0.0, seconds), 3)
    data_store.save("dtn_state", st)
    return snapshot()


def set_profile(profile_id: str) -> dict:
    if profile_id not in profiles():
        raise KeyError(profile_id)
    st = _state()
    if st["schedule"][-1][1] != profile_id:
        st["schedule"].append([st["now"], profile_id])
        data_store.save("dtn_state", st)
    return snapshot()


def reset() -> dict:
    data_store.save("dtn_state", {"now": 0.0, "schedule": [[0.0, settings.DTN_DEFAULT_PROFILE]], "packets": [], "next_id": 200000})
    return snapshot()


def packets_status() -> list[dict]:
    st = _state()
    if not st["packets"]:
        return []
    return run_engine(st["packets"], st["schedule"], until=st["now"] + 30 * 86400, status_at=st["now"])


def snapshot() -> dict:
    st = _state()
    res = packets_status()
    prof = profiles()[st["schedule"][-1][1]]
    waiting = [r for r in res if r["status"] in ("QUEUED", "TRANSMITTING")]
    waiting.sort(key=lambda r: (RANK[r["priority"]], r["created_t"]))
    for r in waiting:  # ETA estimé (None si le lien est en blackout sans fin prévue)
        r["eta_arrival_t"] = r["arrival_t"]
    return {
        "link_clock_s": st["now"],
        "profile": prof,
        "link_up": prof["bandwidth_kbps"] > 0,
        "schedule": st["schedule"],
        "counts": metrics(res)["by_status"],
        "queue": waiting,
        "delivered": [r for r in res if r["status"] in ("DELIVERED", "ACKNOWLEDGED")][-50:],
        "metrics": metrics(res),
    }


def status_of(packet_id: str | None) -> str | None:
    if not packet_id:
        return None
    return next((r["status"] for r in packets_status() if r["packet_id"] == packet_id), None)
