# STIP Project — Domain Breakdown & Status

> For setup commands, UTD19 training workflows, and current validation numbers, see the [project README](../README.md).

This document summarizes what is **implemented**, **partially implemented**, and **planned** across each domain of the Smart Traffic Intelligence Platform (STIP), matching the current codebase.

---

# 1. Machine Learning (`ml/`)

## Implemented
- **DuckDB UTD19 preprocessing (`ml/traffic_queries.py`):** Streams local UTD19 CSV or Parquet files to profile city/detector pairs and export selected detectors to ZSTD-compressed Parquet.
- **Offline 30-minute speed forecasting (`ml/train_speed.py`):** Cleans five-minute windows, joins lagged flows (`flow_0`, `flow_5`, `flow_10`, `flow_15`), `minute`, and `weekday` against `speed_kmh_30m`, and trains a scikit-learn `RandomForestRegressor` (`n_estimators=100`, `min_samples_leaf=5`, `random_state=42`) on a chronological 70/15/15 split.
- **Torino detector `2499` trial (`utd19_torino_2499_trial01`):** 21 usable dates (26 Sep–16 Oct 2016), 4,022 train / 846 validation / 1,142 held-out test rows; validation MAE **3.455 km/h** vs **3.931 km/h** weekday-and-time median baseline.
- **Validation dashboard exporter (`ml/export_dashboard.py`):** Verifies source SHA-256 hash, partitions, and error metrics, then exports hourly validation aggregates to `frontend/src/data/torino-validation.json`.

## Planned
- Evaluate additional UTD19 detectors and final held-out test splits once model selection is frozen.
- Define a serving contract so FastAPI can load a trained speed-forecasting model and run live 30-minute predictions from recent Firestore flow windows.

---

# 2. Backend (`backend/`)

## Implemented
- **FastAPI server (`backend/main.py`):**
  - `GET /` — health check.
  - `POST /traffic/readings` — validates completed five-minute UTC windows (`Reading` model in `backend/traffic_store.py`), computes `flowVehHourLane`, and stores immutable observations in Firestore (`201` created, `200` identical retry, `409` conflict, `422` validation error, `503` emulator unavailable).
  - `GET /roads/{road}/readings?limit=12` — retrieves the most recent observations for a road (`limit` 1–288).
- **Automated tests (`tests/test_app.py`):** Covers validation rules, emulator configuration errors, and Firestore retry/conflict/history behavior when the emulator is running.

## Planned
- Add device authentication and rate limiting for live ESP32 ingestion.
- Add a live speed-forecasting inference endpoint backed by recent five-minute flow windows from Firestore.

---

# 3. Frontend (`frontend/`)

## Implemented
- **React 19 + Vite 8 application (`frontend/`):**
  - **Detector trial (`frontend/src/DetectorTrial.jsx`):** Interactive replay of Torino detector `2499` hourly validation speeds (measured, forecast, and baseline), issue-hour slider, accuracy comparison, split coverage, and hourly data table.
  - **Road readings (`frontend/src/App.jsx`, `frontend/src/RoadReading.jsx`, `frontend/src/traffic.js`):** Road ID lookup that queries `GET /traffic-api/roads/{road}/readings?limit=1` through the Vite dev proxy (`frontend/vite.config.js`).
- **Verification:** `oxlint` linting, `node --test` unit tests (`frontend/test/detector.test.js`, `frontend/test/traffic.test.js`), and `vite build`.

## Planned
- Display live 30-minute speed forecasts alongside incoming sensor readings once live model serving and hardware ingestion are implemented.

---

# 4. Application Database (`firebase.json`, `backend/traffic_store.py`)

## Implemented (Local Emulator)
- **Firebase Firestore:** Configured via `firebase.json` for local development on `127.0.0.1:8085` (project `demo-stip`, anonymous credentials via `FIRESTORE_EMULATOR_HOST`).
- **Data model:** `roads/{roadId}/observations/{sha256(deviceId|source|windowEnd)}` storing immutable five-minute windows (`count`, `observedLanes`, `flowVehHourLane`, `source`, `speedKmh`, `windowSeconds`, `windowEnd`).

## Partially Implemented / Planned
- Production Firebase project configuration, security rules, and service credentials (currently local emulator only).
- Multi-road aggregation and retention policies for live traffic streams.

---

# 5. IoT / Hardware (`iot/`)

## Implemented
- Directory placeholder only (`iot/.gitkeep`). **No firmware or hardware integration exists yet.**

## Planned
- **ESP32 integration:** Wi-Fi connectivity and NTP clock synchronization to align observations to five-minute UTC boundaries.
- **Vehicle detection sensors:** Roadside counting hardware to measure five-minute vehicle counts (and optional speeds).
- **Live ingestion:** Periodic HTTPS `POST /traffic/readings` delivery from ESP32 devices to FastAPI.

---

# Summary Table

| Domain | Stack | Status | Current Scope |
|---|---|---|---|
| Machine Learning | DuckDB, scikit-learn, pandas | Implemented (offline) | UTD19 Torino detector `2499` Random Forest speed forecast (`research_only`) |
| Backend | Python, FastAPI, Uvicorn | Implemented (local) | Health check + Firestore five-minute reading ingestion & history |
| Frontend | React, Vite | Implemented | Torino validation replay dashboard + road readings lookup |
| Application Database | Firebase Firestore | Implemented (emulator) | Immutable five-minute road observations (`demo-stip` emulator) |
| Live Model Serving | FastAPI + scikit-learn | Planned | Not yet implemented |
| IoT / Hardware | ESP32 + vehicle sensors | Planned | Not yet implemented (`iot/.gitkeep` only) |
