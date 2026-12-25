# STIP — Smart Traffic Intelligence Platform

A traffic research dashboard and ingestion backend built with React, Vite, FastAPI, DuckDB, Firebase Firestore, and scikit-learn. The landing page compares 30-minute speed forecasts from an offline Random Forest model against historical measurements from UTD19 detector `2499` in Torino. Choose a validation date, select an issue hour, and compare measured, forecast, and baseline speeds.

## Architecture

| Layer | Technology | Role in repository |
|---|---|---|
| Frontend | React 19 + Vite 8 | Torino validation replay dashboard (`DetectorTrial.jsx`) and road readings lookup (`RoadReading.jsx`) |
| Backend | Python + FastAPI + Uvicorn | Health check and five-minute traffic reading ingestion/query API (`backend/main.py`) |
| Data processing | DuckDB | Local CSV/Parquet profiling and detector extraction (`ml/traffic_queries.py`) |
| Application database | Firebase Firestore (local emulator) | Immutable five-minute road observation storage (`backend/traffic_store.py`, `firebase.json`) |
| Machine learning | scikit-learn (`RandomForestRegressor`) | Offline 30-minute speed forecasting (`ml/train_speed.py`, `ml/export_dashboard.py`) |
| Historical dataset | UTD19 (ETH Zürich) | Five-minute loop-detector flow and speed measurements |
| Current experiment | Torino detector `2499` | Offline validation trial (`utd19_torino_2499_trial01`) |

## Torino trial results (`utd19_torino_2499_trial01`)

| Metric | Value |
|---|---|
| Historical dataset / detector | UTD19 · Torino detector `2499` |
| Usable forecast dates | 21 dates (26 September–16 October 2016) |
| Selected / clean / eligible rows | 6,044 / 6,044 / 6,022 |
| Training / validation / reserved test examples | 4,022 / 846 / 1,142 |
| Validation split window | 10 October–12 October 2016 (test held out from 13 October 2016) |
| Features (6) | `flow_0`, `flow_5`, `flow_10`, `flow_15`, `minute`, `weekday` |
| Target | `speed_kmh_30m` (observed speed 30 minutes after input window end) |
| Random Forest validation MAE | 3.455 km/h |
| Weekday and time median baseline MAE | 3.931 km/h |
| Model status | `research_only` (offline validation; not served live) |

The dashboard chart shows hourly means grouped by forecast issue time. Its measured speed comes from the interval ending 30 minutes after each issue time. Error scores are computed over individual five-minute examples. The final test period is held out.

## Implementation status

| Area | Status | Notes |
|---|---|---|
| UTD19 DuckDB profiling & Parquet export | **Implemented** | `ml/traffic_queries.py`, `ml/train_speed.py` |
| Offline 30-minute Random Forest speed training | **Implemented** | `ml/train_speed.py` (`RandomForestRegressor`, chronological 70/15/15 split) |
| Validation dashboard export & Torino UI replay | **Implemented** | `ml/export_dashboard.py`, `frontend/src/data/torino-validation.json`, `frontend/src/DetectorTrial.jsx` |
| FastAPI five-minute reading ingestion & Firestore storage | **Implemented (local emulator)** | `backend/main.py`, `backend/traffic_store.py`, `firebase.json` (`POST /traffic/readings`, `GET /roads/{road}/readings`) |
| Frontend road readings lookup | **Implemented (local emulator)** | `frontend/src/App.jsx`, `frontend/src/RoadReading.jsx`, `frontend/src/traffic.js` |
| Production Firestore deployment & authentication | **Partially implemented** | Local emulator with anonymous credentials only; no production project config or auth |
| Real-time ML model serving | **Planned** | Trained speed model is `research_only`; no live inference endpoint exists in FastAPI |
| ESP32 firmware & vehicle detection sensors | **Planned** | `iot/` contains only `.gitkeep`; no hardware code or live sensor ingestion exists |
| Live traffic collection & emergency routing | **Planned** | Not implemented |

## Run the local app

From the project root, start the website with Node 24 and npm. The Torino view reads its checked-in validation summary (`frontend/src/data/torino-validation.json`).

```powershell
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run dev -- --host 127.0.0.1 --port 8443 --strictPort
```

Open [the local website](http://127.0.0.1:8443/). For **Road readings**, run the Firestore emulator and FastAPI backend in separate terminals. Local checks used Python 3.14 and Java 21.

Vite proxies `/traffic-api` to FastAPI on port 8000 (`frontend/vite.config.js`). For a static deployment, route that prefix to the API or set `VITE_API_BASE_URL` at build time and allow the frontend origin in FastAPI.

```powershell
# Create the environment on a fresh checkout, then install dependencies.
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Terminal 1 — Local Firestore emulator (127.0.0.1:8085)
npx.cmd --yes firebase-tools@15.40.0 emulators:start --only firestore --project demo-stip

# Terminal 2 — FastAPI backend (127.0.0.1:8000)
$env:FIRESTORE_EMULATOR_HOST = "127.0.0.1:8085"
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

### Record a completed window

The emulator uses project `demo-stip` on `127.0.0.1:8085` (configured in `firebase.json`). The backend opens its Firestore client on the first storage request using anonymous credentials. The local emulator is ephemeral by default. Open the API at `http://127.0.0.1:8000/docs` or try this synthetic example:

```powershell
$body = @{ roadId = "Sample Road"; deviceId = "counter-1"; windowEnd = "2024-01-02T09:05:00Z"; count = 0; observedLanes = 2; source = "simulated" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/traffic/readings -ContentType application/json -Body $body
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/traffic/readings -ContentType application/json -Body $body
Invoke-RestMethod "http://127.0.0.1:8000/roads/Sample%20Road/readings?limit=12"
```

Use an offset-aware timestamp at a completed five-minute boundary, a vehicle count, the number of monitored lanes, and a source of `measured` or `simulated`. Include `speedKmh` when a speed observation is available. The backend normalizes `windowEnd` to UTC and computes `flowVehHourLane = 12.0 * count / observedLanes`. Each road's `observations` subcollection has one immutable document per device, source, and window end. The first write returns `201`, an identical retry returns `200`, and a conflicting retry returns `409`. History returns the newest windows first, with a default limit of `12` and a maximum of `288`.

## Prepare UTD19 locally with DuckDB

Download the measurements CSV from ETH Zürich for local training. UTD19 is a dataset by Loder, Ambühl, Menendez and Axhausen. [UTD19 data access and conditions](https://utd19.ethz.ch/) · [Associated paper](https://doi.org/10.1038/s41598-019-51539-5)

Profile the uncompressed CSV from its local path:

```powershell
.\.venv\Scripts\python.exe -m ml.train_speed "$env:USERPROFILE\Downloads\utd19_u.csv" --profile
```

The profile ranks city and detector pairs by the number of rows with both nonnegative finite flow and speed. It scans the local file with DuckDB. The CSV should include `city`, `detid`, `day`, `interval`, `flow`, `speed`, and `error`. The reader detects the delimiter and accepts an explicit `--sep`. Use the exact detector ID including any leading zeros. Choose a pair with five-minute intervals and speed observations in km/h.

```powershell
$source = "$env:USERPROFILE\Downloads\utd19_u.csv"
$city = Read-Host "City from the profile"
$detector = Read-Host "Detector ID from the profile"
$subset = ".\ml\runs\detector.parquet"
.\.venv\Scripts\python.exe -m ml.train_speed $source --city $city --detector $detector --export $subset
.\.venv\Scripts\python.exe -m ml.train_speed $subset --profile
.\.venv\Scripts\python.exe -m ml.train_speed $subset --city $city --detector $detector --out .\ml\runs\speed_trial_01
```

Export writes a new ZSTD-compressed Parquet file on a local filesystem with hard-link support, such as NTFS. It preserves raw values and quality flags. Training loads only the selected detector into pandas, interprets `interval` as seconds from local midnight at window start, and expects an ISO date by default (`--date-format` overrides this). The trainer treats blank, `0`, `0.0`, `false`, `NA`, `NaN`, and `null` as clear error flags.

The research candidate (`RandomForestRegressor`, `n_estimators=100`, `min_samples_leaf=5`, `random_state=42`) uses current and lagged five-minute flows (`flow_0`, `flow_5`, `flow_10`, `flow_15`), local minute of day (`minute`), and weekday (`weekday`). The target is observed speed in km/h (`speed_kmh_30m`) exactly 30 minutes after the input window ends. Training requires at least 10 usable dates, joins by exact clock time across gaps, and evaluates later dates chronologically. Each run writes `candidate.joblib` and `report.json` into a new directory.

### Reproduce the Torino dashboard

The following commands train the same fixed candidate in a fresh directory and regenerate `frontend/src/data/torino-validation.json`. The exporter verifies the source SHA-256 hash, partition sizes, and validation errors against the saved trial. Raw measurements, local Parquet extracts, and experiment directories remain outside Git.

```powershell
$source = "$env:USERPROFILE\Downloads\utd19_u.csv"
$run = ".\ml\runs\utd19_torino_2499_$(Get-Date -Format yyyyMMdd_HHmmss)"
.\.venv\Scripts\python.exe -m ml.train_speed $source --city torino --detector 2499 --validation-only --out $run
.\.venv\Scripts\python.exe -m ml.export_dashboard $source $run
```

### Repeat the local checks

With the Firestore emulator running, use the following commands in a second terminal. The fixture (`ml/sample_data/synthetic_traffic.csv`) has 13 synthetic rows across three city/detector pairs. The tests also generate a temporary ten-day series for the offline training check.

```powershell
$env:FIRESTORE_EMULATOR_HOST = "127.0.0.1:8085"
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe -m ml.train_speed .\ml\sample_data\synthetic_traffic.csv --profile
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
```

## Roadmap (Planned / Not Yet Implemented)

The following capabilities are planned for the next phase of STIP and are **not implemented** in this repository:

1. **ESP32 hardware integration:** Provision ESP32 microcontrollers with Wi-Fi connectivity and reliable NTP time synchronization for five-minute window alignment.
2. **Vehicle detection sensors:** Connect and calibrate roadside vehicle-counting sensors to produce five-minute vehicle counts (and optional speed estimates).
3. **Real-time data collection & FastAPI ingestion:** Publish completed five-minute sensor payloads over HTTPS from ESP32 nodes to `POST /traffic/readings` with device authentication and Firestore persistence.
4. **Live traffic forecasting:** Serve trained speed-forecasting models from FastAPI using recent Firestore five-minute flow windows (`flow_0`–`flow_15`, `minute`, `weekday`) to produce live 30-minute speed predictions in the React dashboard.

## Project layout

- `frontend/` — React + Vite dashboard, Torino validation summary (`src/data/torino-validation.json`), road readings lookup, and locally bundled font assets.
- `backend/` — FastAPI server (`main.py`) and local Firestore observation store (`traffic_store.py`).
- `ml/` — DuckDB UTD19 queries (`traffic_queries.py`), offline Random Forest speed trainer (`train_speed.py`), validation dashboard exporter (`export_dashboard.py`), and synthetic test fixture (`sample_data/synthetic_traffic.csv`).
- `tests/` — Backend API and offline ML pipeline unit tests (`test_app.py`, `test_training.py`). Frontend tests live in `frontend/test/`.
- `iot/` — Placeholder for planned ESP32 firmware (`.gitkeep` only).
- `docs/` — Team domain breakdown and progress summary.
- `firebase.json` — Local Firestore emulator configuration (`127.0.0.1:8085`).
