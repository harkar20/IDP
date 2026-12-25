# STIP Repository Cleanup Report

**Date:** 2026-12-25  
**Scope:** Repository-wide architecture, documentation, and consistency audit against actual source code.

---

## 1. Files Modified

| File | Summary of changes |
|---|---|
| `README.md` | Added explicit Architecture table, verified Torino `utd19_torino_2499_trial01` metrics and feature list against `frontend/src/data/torino-validation.json` and `ml/train_speed.py`, added an Implementation Status table distinguishing implemented vs. partially implemented vs. planned features, and added a concise Planned Roadmap section covering ESP32, vehicle detection sensors, real-time ingestion, and live traffic forecasting. |
| `docs/STIP_Domain_Breakdown.md` | Reconciled all five domain sections (ML, Backend, Frontend, Application Database, IoT/Hardware) with the actual repository. Replaced outdated PostgreSQL, OSRM, Leaflet/OpenStreetMap, and single-button hardcoded frontend notes with the current React + Vite, FastAPI, DuckDB, Firebase Firestore emulator, and UTD19 Torino `2499` Random Forest implementation. |
| `docs/STIP_Progress_Summary.md` | Replaced contradictory setup commands, folder layout, and status table (which still referenced PostgreSQL, Leaflet/OpenStreetMap, hardcoded test buttons, and `http://localhost:5173`) with the verified architecture, implemented capabilities, and next-phase roadmap. |
| `REPOSITORY_CLEANUP_REPORT.md` | Created this audit and verification report. |

*(Note: Obsolete Bengaluru dataset files, model artifacts, frontend components, map assets, and endpoint code were removed in commit `4135d54` prior to this documentation audit and re-verified as absent during this pass.)*

---

## 2. Inconsistencies Corrected

1. **Application database mismatch (PostgreSQL vs. Firebase Firestore):**
   - `docs/STIP_Domain_Breakdown.md` and `docs/STIP_Progress_Summary.md` previously instructed contributors to install PostgreSQL, design relational tables (`area`, `road`, `weather`, `incidents`, `predicted congestion number`), and set up OSRM.
   - **Authority (`backend/traffic_store.py`, `firebase.json`):** The application database is **Firebase Firestore** (local emulator on `127.0.0.1:8085`, project `demo-stip`, anonymous credentials), storing immutable five-minute documents under `roads/{roadId}/observations/{sha256(deviceId|source|windowEnd)}`.
2. **Frontend implementation mismatch (hardcoded test button & Leaflet map vs. Torino replay + road lookup):**
   - `docs/STIP_Domain_Breakdown.md` and `docs/STIP_Progress_Summary.md` claimed the frontend was a single hardcoded "Get Prediction" button on `http://localhost:5173` and called for Leaflet/OpenStreetMap integration.
   - **Authority (`frontend/src/App.jsx`, `frontend/src/DetectorTrial.jsx`, `frontend/src/RoadReading.jsx`, `frontend/package.json`, `frontend/vite.config.js`):** The frontend is a React 19 + Vite 8 dashboard with two views—**Detector trial** (interactive Torino `2499` validation replay) and **Road readings** (Firestore road ID lookup via `/traffic-api` proxy to port `8000`)—and has no Leaflet or OpenStreetMap dependency.
3. **Backend & setup command drift:**
   - `docs/STIP_Progress_Summary.md` listed `pip install fastapi uvicorn joblib scikit-learn pandas` and `uvicorn main:app --reload`, omitting `duckdb`, `google-cloud-firestore`, `httpx`, `requirements.txt`, and `FIRESTORE_EMULATOR_HOST`.
   - Reconciled all documentation to reference `requirements.txt` and the local Firestore emulator workflow in `README.md`.
4. **ML methodology & experiment verification:**
   - Verified `ml/train_speed.py`, `ml/traffic_queries.py`, `ml/export_dashboard.py`, and `frontend/src/data/torino-validation.json`:
     - Engine: DuckDB (`2.0.1`) for CSV/Parquet profiling and detector selection.
     - Model: scikit-learn (`1.9.0`) `RandomForestRegressor(n_estimators=100, min_samples_leaf=5, random_state=42, n_jobs=2)`.
     - Features: `flow_0`, `flow_5`, `flow_10`, `flow_15`, `minute`, `weekday`; target: `speed_kmh_30m`.
     - Torino detector `2499` (`utd19_torino_2499_trial01`): 21 usable dates (26 Sep–16 Oct 2016), 6,044 clean windows, 6,022 eligible rows, 4,022 train / 846 validation / 1,142 held-out test; validation MAE **3.455 km/h** vs **3.931 km/h** baseline; status `research_only`.

---

## 3. Obsolete References Removed

- **Bengaluru / Bangalore dataset & model references:** Verified **0 occurrences** of `bengaluru`, `bangalore`, `congestion_model`, `predict-congestion`, `corridors.json`, `BengaluruBasemap`, `NetworkMap`, `Predictor`, or Bengaluru road/area names across all tracked source, test, config, and documentation files.
- **PostgreSQL & OSRM references:** Removed all outdated PostgreSQL schema/setup instructions and OSRM references from `docs/STIP_Domain_Breakdown.md` and `docs/STIP_Progress_Summary.md`. Verified **0 occurrences** remain across the repository.
- **Leaflet / OpenStreetMap references:** Removed all outdated map-integration references from `docs/STIP_Domain_Breakdown.md` and `docs/STIP_Progress_Summary.md`. Verified **0 occurrences** remain across the repository.

---

## 4. Build and Test Results

| Check | Command | Result |
|---|---|---|
| Frontend lint | `npm.cmd --prefix frontend run lint` | **PASS** — `oxlint`: 0 warnings, 0 errors (9 files) |
| Frontend unit tests | `npm.cmd --prefix frontend test` | **PASS** — 2/2 tests passed (`detector.test.js`, `traffic.test.js`) |
| Frontend production build | `npm.cmd --prefix frontend run build` | **PASS** — Vite built `dist/` (`index.html`, CSS 24.96 kB, JS 215.28 kB) |
| Backend & ML unit tests | `.\.venv\Scripts\python.exe -m unittest discover -v` | **PASS** — 6 tests discovered: **5 passed**, **1 skipped** (`test_firestore_retries_zero_conflict_and_recent_history` skipped because the local Firestore emulator was not running) |
| Obsolete reference scan | PowerShell `Select-String` across tracked files | **PASS** — 0 obsolete Bengaluru, PostgreSQL, OSRM, or Leaflet references found |

---

## 5. Remaining Issues

1. **Unused CSS rules in `frontend/src/App.css`:** Some legacy styles from the removed map/scenario views remain in `frontend/src/App.css`. Left untouched to avoid unnecessary refactoring; can be pruned in a dedicated frontend cleanup pass.
2. **CORS origins in `backend/main.py`:** `CORSMiddleware` currently lists `http://localhost:5173` and `http://localhost:5174`. Local development works via Vite's `/traffic-api` proxy (`frontend/vite.config.js`), so no code change was required, but direct cross-origin requests from `http://127.0.0.1:8443` or a deployed static origin will require updating `allow_origins`.
3. **Firestore emulator integration test skipped without running emulator:** Running `test_firestore_retries_zero_conflict_and_recent_history` requires starting the Firebase Firestore emulator (`127.0.0.1:8085`) and setting `FIRESTORE_EMULATOR_HOST=127.0.0.1:8085`.
4. **Local `ml/runs/utd19_torino_2499_trial01` permissions:** This gitignored local experiment folder returned `Access denied` during recursive directory enumeration on the local machine; it is excluded by `.gitignore` and not part of the Git repository.

---

## 6. Unimplemented / Planned Features

The following features are **not implemented** in the current repository and are documented as planned roadmap items:

- **ESP32 hardware integration:** `iot/` currently contains only `.gitkeep`.
- **Vehicle detection sensors:** No sensor drivers, counting logic, or hardware calibration code exist.
- **Real-time traffic data collection:** No live field devices are streaming observations to the backend.
- **Authenticated FastAPI hardware ingestion & production Firestore deployment:** Current Firestore integration uses the local `demo-stip` emulator with anonymous credentials only; no device auth, production Firebase project config, or security rules are deployed.
- **Live ML model serving / real-time traffic forecasting:** The Torino Random Forest speed model is `research_only` (offline validation export in `frontend/src/data/torino-validation.json`); FastAPI has no live inference endpoint.
- **Emergency routing:** Not implemented.
