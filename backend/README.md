# Backend – Crew Health Digital Twin (simulation, usage non clinique)

FastAPI + stockage JSON (en attendant la base de données). Python 3.10+.

## Démarrage

```bash
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows : .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000               # docs interactives : http://localhost:8000/docs
```

Au premier lancement, si `app/data/` est vide, les CSV/JSON de `seed/` sont importés automatiquement.
Réimporter à tout moment : `POST /api/data/import-test` (ou `python -m scripts.import_csv`).
Tests : `pytest` (la logique métier est testée ; `tests/test_api.py` demande fastapi + httpx).

## Les 2 profils (en-tête `X-API-Key`)

| Profil | Clé de démo | Accès |
|---|---|---|
| 1 – à bord (équipage / médecin de bord) | `onboard-demo-key` | `/api/crew`, `/api/health`, `/api/countermeasures`, `/api/inventory`, `/api/dtn`, `/api/simulation`, `/api/data` |
| 2 – responsable médical Terre | `earth-demo-key` | `/api/earth` (bulletins quotidiens, urgences), `/api/dtn` (simulation de file) |

`AUTH_DISABLED=1` désactive l'authentification pendant le dev du frontend. Clés réelles : `ONBOARD_API_KEY`, `EARTH_API_KEY`.

## Fonctionnalités du profil 1 -> endpoints

| Fonctionnalité | Endpoint |
|---|---|
| Crew Monitoring | `GET /api/crew`, `GET /api/crew/{id}`, `GET /api/crew/{id}/timeseries` |
| Health Alerts | `GET /api/health/alerts`, `POST /api/health/alerts/{id}/status`, `POST /api/health/scan` |
| Risk Assessment | `GET /api/health/risk`, `GET /api/health/risk/{id}` |
| Health Forecast (48 h) | `GET /api/health/forecast/{id}` |
| Anomaly Detection | `GET /api/health/anomalies` |
| Countermeasure Management | `GET /api/countermeasures`, `POST /api/countermeasures/{alert_id}/decision` |
| Medical Inventory | `GET /api/inventory` |
| DTN Communication | `GET /api/dtn/status`, `POST /api/dtn/send`, `/advance`, `/profile`, `/reset` |
| Mission Simulation | `GET /api/simulation/scenarios`, `POST /api/simulation/run` |
| Crew History | `GET /api/crew/{id}/history` |
| Import de données de test | `POST /api/data/import-test` (seed/ ou fichiers envoyés en multipart) |

Profil 2 : `GET /api/earth/daily-reports?day=`, `GET /api/earth/emergencies`, `POST /api/dtn/simulate` (file à priorités vs FIFO).
Paramètre utile pour les démos : `as_of_day` (rejoue l'état de la mission à un jour donné, ex. 14.6 = tempête de radiation, 20 = dérive d'AST-02).

## Ce que les données montrent (et que le backend détecte)

* 5 astronautes, 21 jours, 1 relevé / 5 min. Ligne de base personnelle **par heure du jour** (rythme circadien) sur les 5 premiers jours.
* Jours 14-15,2 : épisode de radiation (~107 µSv/h contre ~19 normalement) -> `Elevated_Radiation_Exposure` pour tout l'équipage.
* AST-02 dérive à partir du jour ~18 (température, FC, HRV, SpO2, sommeil) -> `Systemic_Fatigue_Or_Early_Inflammation` puis `Critical_Multivariate_Drift`.
* Nettoyage à l'import : timestamps hétérogènes (ISO, `YYYY-MM-DD HH:MM`, epoch), 444 valeurs HRV manquantes (gérées, pas imputées), 148 pics de FC > 120 bpm (médiane glissante d'1 h).
* DTN : journal de 5 500 paquets (88 % ROUTINE / 10 % ADVISORY / 1,6 % CRITICAL, ~4 % retransmis) utilisé pour générer le trafic simulé.

## Contrats d'intégration

**ML (équipe ML)** – si `ML_SERVICE_URL` est défini, le backend appelle `POST {url}/predict` ; sinon il utilise son modèle local de secours (`ml_service.py`), donc rien ne bloque. Détails du contrat dans `app/integrations/ml_client.py` (les `type` d'anomalies doivent être les `indication` du JSON des contre-mesures).

**Base de données (collègue BD)** – seuls 4 points sont à rebrancher dans `app/services/data_store.py` : `load()`, `save()`, `biometrics_by_crew()`, `cabin_index()`. Tables suggérées : `astronauts`, `biometrics` (13 colonnes du CSV), `cabin_environment`, `dtn_packets`, `alerts` (avec contre-mesure embarquée), `inventory` + `consumption_log`.

**Frontend** – le contrat est la doc OpenAPI (`/docs`, `/openapi.json`). CORS ouvert par défaut (`CORS_ORIGINS`).

## Écarts avec votre arborescence
Ajouts : `api/earth.py` (profil 2), `api/data_import.py` (import test), `services/alert_service.py`, `services/data_store.py`, `data/{cabin,dtn_log,dtn_state}.json`, `seed/`, `scripts/`, `tests/`. `core/security.py` = clés d'API + rôles (pas de comptes/JWT).

## Limites connues
* L'état du lien DTN (`dtn_state.json`) est une simulation : l'horloge n'avance que via `/api/dtn/advance`.
* Le modèle local est à base de règles/tendances, pas un modèle entraîné : à remplacer/compléter par celui de l'équipe ML.
* Les noms d'actions de `ml_service`/seuils sont dans `core/config.py` : à ajuster avec le cahier des charges.
