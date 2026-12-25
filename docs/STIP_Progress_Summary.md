# STIP Project — Progress Summary

> Current architecture, setup instructions, and UTD19 workflows are maintained in the [project README](../README.md).

---

## 1. Project Overview

**STIP (Smart Traffic Intelligence Platform)** is a traffic forecasting and road-observation platform built with:

- **Frontend:** React + Vite
- **Backend:** Python + FastAPI
- **Data processing:** DuckDB
- **Application database:** Firebase Firestore (local emulator)
- **Machine learning:** scikit-learn (`RandomForestRegressor`)
- **Historical dataset:** UTD19 (ETH Zürich)
- **Current experiment:** Torino detector `2499`

---

## 2. Historical Dataset & Offline Speed Forecasting (`ml/`)

- UTD19 detector coverage is profiled locally using DuckDB (`ml/traffic_queries.py`), which streams CSV or Parquet files without loading the full dataset into memory.
- The current trial (`utd19_torino_2499_trial01`) uses five-minute observations from Torino detector `2499` across 21 usable dates (26 September–16 October 2016).
- `ml/train_speed.py` trains a `RandomForestRegressor` (`n_estimators=100`, `min_samples_leaf=5`, `random_state=42`) using six features (`flow_0`, `flow_5`, `flow_10`, `flow_15`, `minute`, `weekday`) to predict `speed_kmh_30m` 30 minutes ahead.
- Chronological split: 4,022 training rows, 846 validation rows (10–12 October 2016), and 1,142 held-out test rows (from 13 October 2016).
- Validation MAE: **3.455 km/h** vs **3.931 km/h** for the weekday-and-time median baseline.
- `ml/export_dashboard.py` verifies source hashes and error metrics before writing hourly validation aggregates to `frontend/src/data/torino-validation.json`.
- **Current status:** `research_only` (offline training and validation; not served live by FastAPI).

---

## 3. Backend & Application Database (`backend/`, `firebase.json`)

- `backend/main.py` exposes:
  - `GET /` — health check.
  - `POST /traffic/readings` — validates completed five-minute UTC windows and writes immutable observation documents to Firestore (`201` created, `200` idempotent retry, `409` conflict).
  - `GET /roads/{road}/readings?limit=12` — returns the newest stored observations for a road (up to `288`).
- `backend/traffic_store.py` connects to the local Firebase Firestore emulator (`127.0.0.1:8085`, project `demo-stip`, configured in `firebase.json`) via `FIRESTORE_EMULATOR_HOST`.

---

## 4. Frontend (`frontend/`)

- Built with React 19 and Vite 8 (`frontend/vite.config.js` proxies `/traffic-api` to `http://127.0.0.1:8000`).
- **Detector trial (`DetectorTrial.jsx`):** Displays the Torino detector `2499` hourly validation chart, issue-hour slider, accuracy comparison, split coverage, and hourly data table.
- **Road readings (`App.jsx`, `RoadReading.jsx`, `traffic.js`):** Allows looking up the latest stored five-minute window for a given road ID from the FastAPI/Firestore backend.

---

## 5. Repository Structure

```text
frontend/        React + Vite dashboard, Torino validation JSON, and frontend tests
backend/         FastAPI server (main.py) and Firestore observation store (traffic_store.py)
ml/              DuckDB UTD19 queries, offline Random Forest trainer, dashboard exporter, synthetic fixture
tests/           Backend API and offline ML pipeline unit tests
iot/             Placeholder for planned ESP32 firmware (.gitkeep)
docs/            Team domain breakdown and progress summary
firebase.json    Local Firestore emulator configuration
```

---

## 6. Implementation Status

| Capability | Status |
|---|---|
| DuckDB UTD19 profiling & Parquet export | Implemented |
| Offline Random Forest 30-minute speed forecasting (Torino `2499`) | Implemented |
| Torino validation replay dashboard (`DetectorTrial.jsx`) | Implemented |
| FastAPI five-minute reading API + local Firestore emulator storage | Implemented (local emulator) |
| Frontend road readings lookup (`RoadReading.jsx`) | Implemented (local emulator) |
| Production Firestore deployment & authentication | Partially implemented (emulator only) |
| Live ML model serving via FastAPI | Planned |
| ESP32 firmware & vehicle detection sensors | Planned |
| Real-time field traffic collection | Planned |

---

## 7. Next Phase Roadmap (Planned)

1. **ESP32 integration & vehicle detection sensors:** Build firmware to count vehicles in aligned five-minute UTC windows.
2. **Real-time data collection & FastAPI ingestion:** Stream authenticated readings from field devices to `POST /traffic/readings` and persist them in Firestore.
3. **Live traffic forecasting:** Serve a trained speed-forecasting model from FastAPI using recent Firestore flow windows and surface live 30-minute forecasts in the web dashboard.
