**BioAstra**

**Autonomous crew health monitoring and delay-tolerant mission communications for deep-space habitats.**

Built for Eclipsa Hackathon ,Track 3, by a team of four, in roughly 36 hours.

**The problem**

On a Mars-class mission, a medical emergency can't wait for Earth. One-way light time to Mars is up to 22 minutes,  so a round-trip consult can cost the better part of an hour , and during a solar conjunction, the link disappears entirely. A crew also can't realistically ship a human flight surgeon on every mission.

BioAstra is a self-contained habitat system that:

1. Watches crew vital signs continuously and distinguishes a genuine physiological drift from sensor noise, a bad night's sleep, or normal circadian variation.
2. Decides locally, in real time, without needing to reach Earth first.
3. Proposes a concrete, auditable countermeasure from a fixed, commander-approved playbook — and checks it against actual onboard stock before suggesting it.
4. Queues anything Earth needs to know on a delay-tolerant network (DTN) link that models real light-time delay and bandwidth, including total blackout.

A human (the commander, or Earth Medical once the message arrives) always makes the final call. BioAstra's job is to surface the right alert at the right time with enough evidence to act on, not to replace a physician.

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                           FastAPI backend                            │
│                                                                        │
│  /crew        /health        /alerts        /countermeasures         │
│  /inventory   /dtn           /earth         /simulation               │
└───────────────┬────────────────────────────────────────┬─────────────┘
                │                                        │
       ┌────────▼─────────┐                   ┌──────────▼─────────┐
       │  health_service    │                   │ live_dtn_service    │
       │  alert_service     │                   │ (priority queue,    │
       │  simulation_service│◄──────────────────┤  light-time +       │
       └────────┬───────────┘  scenario inject  │  bandwidth model)   │
                │                               └─────────────────────┘
       ┌────────▼─────────┐
       │   ml_service       │  remote call first (HTTP, 10s timeout)
       │  (remote-first,    │──────────► external ML microservice
       │   local fallback)  │             (temporal triage engine, see below)
       └────────┬───────────┘
                │ falls back to…
       ┌────────▼──────────────────────────────────────────────┐
       │  local statistical fallback engine (always available)   │
       │  personal hourly baselines → z-scores → smoothing →      │
       │  cross-sensor corroboration → confirmed-run triage        │
       └───────────────────────────────────────────────────────────┘
                │
       ┌────────▼─────────┐
       │  SQLite (aiosqlite)│  crew / biometrics / cabin / DTN history /
       │                     │  countermeasures / inventory / alerts
       └─────────────────────┘
```

The design deliberately has two independent decision layers:

- A local fallback engine (`ml_service.py`) that needs nothing but the SQLite database. It must work even if every other service is down, this is the layer that actually keeps a crew member safe if the network is gone.
- A heavier research-grade temporal engine (`temporal.py`, `biometrics.py`, `episode_detector.py`, `outlook.py`, `mission_reference.py`, trained and benchmarked offline against the synthetic mission archive) that the remote ML service can serve. It adds per-crew personal calibration, a confirmed-state alert state machine, multivariate corroboration, rapid-change detection, and 6/12/24/48h scenario-probability forecasting. `ml_service` calls it first and only drops to the simple fallback if the remote call fails or times out.

This split exists on purpose: never let the system's richest model become a single point of failure. If the remote engine is unreachable, the habitat still gets a usable, if simpler, triage.

---

## Core capabilities

### 1. Crew health monitoring (`/health`, `/crew`)
- Per-astronaut assessment: **Nominal / Advisory / Critical / Insufficient** triage, with the top contributing vitals ("drivers") and their signed deviation.
- Personal baselines computed per hour-of-day, so a resting heart rate at 3 a.m. isn't compared against a baseline built from exercise periods.
- Requires corroboration across **independent sensor families** (cardiac, blood pressure, SpO₂, temperature) before escalating , a single noisy sensor can't trigger an alert on its own.
- Requires a **run of consecutive confirmations** before changing triage level, and distinguishes "not enough data" (`Insufficient`) from "genuinely fine" (`Nominal`).
- 6h / 12h / 24h / 48h **scenario probability forecasting**.
- Cabin environment flags (CO₂, pressure, temperature) as supporting context, never the sole trigger.

### 2. Alerting (`/alerts`)
- `POST /alerts/scan` assesses every crew member and opens/escalates alerts idempotently.
- A newly opened or escalated **Critical** alert automatically queues a priority message to Earth over DTN.
- Alerts track status (`OPEN → ACKNOWLEDGED → RESOLVED`) independently of the countermeasure decision attached to them.

### 3. Countermeasure decision support (`/countermeasures`, `/alerts/.../countermeasure`)
- A fixed, pre-approved list of 5 countermeasures, each tied to a specific physiological **indication** (e.g. circadian sleep debt, elevated radiation exposure, critical multivariate drift).
- Before ever being suggested, a countermeasure is checked against **live onboard inventory** , if stock is insufficient, the system says so explicitly (`insufficient_stock`) rather than recommending something impossible to execute.
- Nothing is applied automatically. A human must `validate` (which consumes the resource) or `reject` the proposal.

### 4. Delay-Tolerant Networking core (`/dtn`, `/earth/dtn`)
- Three configurable link profiles: **LEO** (1 s light time, 10 Mbps), **Mars deep-space** (22-minute light time, 32 kbps), and **solar-conjunction blackout** (zero bandwidth).
- Priority-ordered message queue (`CRITICAL > HIGH > NORMAL > LOW`) with a realistic lifecycle: `PENDING → IN_TRANSIT → AWAITING_ACK → DELIVERED` (or `FAILED` after retry exhaustion).
- Transmission-time estimator that accounts for both payload size over bandwidth **and** one-way light time — a zero-bandwidth profile correctly reports the link as a blackout rather than silently "succeeding."
- 5,500-record historical packet log for analytics on link reliability and retransmission behavior.

### 5. Mission simulation (`/simulation`)
- Injects six physiologically-motivated scenarios (acute coherent change, slow 6h ramp, sleep debt, radiation event, a deliberately *artifact-like* sensor fault, etc.) into a copy of a crew member's **real recent history** — nothing is persisted.
- Reports the exact minute the first Advisory/Critical would fire and estimates when that alert would physically reach Earth under the chosen DTN link — the key number for arguing the system is actually useful at Mars distance.
- Supports overriding inventory to test "what if we're out of radioprotectant" style edge cases.

### 6. Earth Medical Control (`/earth`)
- Rolled-up daily report per crew member (24h vitals, sleep, cumulative radiation dose, open alerts).
- A dedicated `/emergencies` view of every open Critical alert and the live status of its DTN message.

---

## Data

The system ships with a self-consistent synthetic dataset (5 crew members, 5-minute sampling cadence):

| Dataset | Rows | Notes |
|---|---|---|
| `crew_biometrics` | 30,240 | HR, HRV, BP, SpO₂, core temp, sleep, exercise, cumulative radiation dose — 5 crew over ~21 mission days |
| `cabin_environment` | 6,048 | Pressure, CO₂, temperature, ambient radiation, lighting mode |
| `dtn_historical_packet_log` | 5,500 | Priority, payload size, status, retransmit count |
| `countermeasures_inventory_and_links` | 5 protocols / 4 resources | Permitted countermeasures, shipboard stock, DTN link profiles |

`check_db.py` is a sanity script that re-validates row counts and the biometrics↔cabin join after import — run it after loading the database to make sure nothing was dropped.

A larger offline research track (`biometrics.py`, `temporal.py`, `independent_missions.py`, `stress_replay.py`, `compare_models.py`) trains and stress-tests the richer temporal triage engine against an extended synthetic archive with labelled health episodes, evaluates it against freshly generated independent missions (different random seed, never seen during training), and replays targeted perturbations (spikes, sensor bias, missing data, slow ramps) to verify response-time and false-alarm requirements before it's ever served to the live API.

---

## Tech stack

- **Backend:** FastAPI + Pydantic, served with Uvicorn
- **Database:** SQLite via SQLAlchemy / `aiosqlite`
- **Modeling:** NumPy / pandas (ridge regression baselines, regularized logistic episode detector, EWMA-smoothed anomaly scoring)
- **Config:** `pydantic-settings` + `.env`
- **Tests:** `pytest` (see `test_temporal.py` for the engine's regression suite — causality, missing-data handling, replay-order independence, idempotent escalation, etc.)

---

## Running it

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure (.env is provided with sensible local defaults)

# 3. Start the API
uvicorn bioastra.main:app --reload --host 127.0.0.1 --port 8000
```

The API is served under the `/api` prefix (configurable via `API_PREFIX` in `.env`). Interactive docs are available at `http://127.0.0.1:8000/docs` once running.

If a separate ML microservice is deployed, point `ML_SERVICE_URL` at it; `ml_service.py` will use it automatically and fall back to the local engine on any failure or timeout, with no API-level change for callers.

### Running the test suite

```bash
pytest test_temporal.py -v
```

### Rebuilding the offline model (research track)

```bash
python biometrics.py              # ridge baseline regression + anomaly evidence
python temporal.py                # full temporal triage engine, writes temporal_model.json
python compare_models.py          # benchmark against alternative estimators
python independent_missions.py    # evaluate on freshly generated, unseen missions
python stress_replay.py           # targeted perturbation / response-time checks
```

---

## Design principles we held ourselves to

- **Fail safe, not silent.** Missing or implausible data (`inf`, an unknown crew ID, an unrecognized lighting mode) produces an explicit `Insufficient` triage — never a guessed answer.
- **A human always closes the loop.** The system proposes; it never dispenses medication or re-tasks the crew on its own.
- **Respect the physics of the link.** Every DTN estimate includes real light-time delay, and a zero-bandwidth profile is a blackout, not a slow connection.
- **Inventory is ground truth.** A countermeasure is never recommended as "available" if the stock to actually perform it isn't there.
- **Single alert per rising edge.** Escalating an alert from Advisory to Critical re-triggers Earth notification exactly once ,tested explicitly for idempotency under a replayed scan.

---

## Disclaimer

This project was built in a time-boxed hackathon against **synthetic data only**. It is a decision-support concept demonstrator, not a certified medical device, and must never be used to make real health or mission decisions.

---

## Team

Built by a team of 4 (SADIM) for Eclipsa Hackathon, Track 3  "BioAstra: Autonomous Crew Health & DTN Mission Core."
