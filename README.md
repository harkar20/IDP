# STIP — Smart Traffic Intelligence Platform

A traffic research dashboard built with React, FastAPI, DuckDB and scikit-learn. The landing page compares 30-minute speed forecasts with historical measurements from UTD19 detector `2499` in Torino. Choose a validation date, select an issue hour, and compare measured, forecast and baseline speeds.

| Torino trial | Result |
|---|---|
| Usable forecast dates | 26 September–16 October 2016 |
| Training / validation / reserved test examples | 4,022 / 846 / 1,142 |
| Random forest validation MAE | 3.455 km/h |
| Weekday and time median validation MAE | 3.931 km/h |

The chart shows hourly means grouped by forecast issue time. Its measured speed comes from the interval ending 30 minutes after each issue time. The error scores use individual five-minute examples. The final test period is held out.

**Road readings** retrieves recorded five-minute windows from the local Firestore emulator.

## Run the local app

From the project root, start the website with Node 24 and npm. The Torino view reads its checked-in validation summary.

```powershell
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run dev -- --host 127.0.0.1 --port 8443 --strictPort
```

Open [the local website](http://127.0.0.1:8443/). For road readings, run the services below in separate terminals. The local checks used Python 3.14 and Java 21.

Vite proxies `/traffic-api` to FastAPI on port 8000. For a static deployment, route that prefix to the API or set `VITE_API_BASE_URL` at build time and allow the frontend origin in FastAPI.

```powershell
# Create the environment on a fresh checkout, then install the dependencies.
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Terminal 1
npx.cmd --yes firebase-tools@15.40.0 emulators:start --only firestore --project demo-stip

# Terminal 2
$env:FIRESTORE_EMULATOR_HOST = "127.0.0.1:8085"
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

### Record a completed window

The emulator uses project `demo-stip`. The backend opens its client on the first storage request and uses anonymous credentials. The local emulator is ephemeral by default. Open the API at `http://127.0.0.1:8000/docs` or try this synthetic example.

```powershell
$body = @{ roadId = "Sample Road"; deviceId = "counter-1"; windowEnd = "2024-01-02T09:05:00Z"; count = 0; observedLanes = 2; source = "simulated" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/traffic/readings -ContentType application/json -Body $body
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/traffic/readings -ContentType application/json -Body $body
Invoke-RestMethod "http://127.0.0.1:8000/roads/Sample%20Road/readings?limit=12"
```

Use an offset-aware timestamp at a completed five-minute boundary, a vehicle count, the number of monitored lanes and a source of `measured` or `simulated`. Include `speedKmh` when a speed observation is available. The backend normalizes the window end to UTC. Each road's `observations` subcollection has one immutable document per device, source and window end. The first write returns 201, an identical retry returns 200, and a conflicting retry returns 409. History returns the newest windows first, with a default limit of 12 and a maximum of 288.

## Prepare UTD19 locally with DuckDB

Download the measurements CSV from ETH Zürich for local training. UTD19 is a dataset by Loder, Ambühl, Menendez and Axhausen. [UTD19 data access and conditions](https://utd19.ethz.ch/) · [Associated paper](https://doi.org/10.1038/s41598-019-51539-5)

Profile the uncompressed CSV from its local path.

```powershell
.\.venv\Scripts\python.exe -m ml.train_speed "$env:USERPROFILE\Downloads\utd19_u.csv" --profile
```

The profile ranks city and detector pairs by the number of rows with both nonnegative finite flow and speed. It scans the local file with DuckDB. The CSV should include `city`, `detid`, `day`, `interval`, `flow`, `speed` and `error`. The reader detects the delimiter and accepts an explicit `--sep`. Use the exact detector ID including any leading zeros. Choose a pair with five-minute intervals and speed observations in km/h.

```powershell
$source = "$env:USERPROFILE\Downloads\utd19_u.csv"
$city = Read-Host "City from the profile"
$detector = Read-Host "Detector ID from the profile"
$subset = ".\ml\runs\detector.parquet"
.\.venv\Scripts\python.exe -m ml.train_speed $source --city $city --detector $detector --export $subset
.\.venv\Scripts\python.exe -m ml.train_speed $subset --profile
.\.venv\Scripts\python.exe -m ml.train_speed $subset --city $city --detector $detector --out .\ml\runs\speed_trial_01
```

Export writes a new compressed Parquet file on a local filesystem with hard-link support, such as NTFS. It preserves raw values and quality flags. Training loads only the selected detector into pandas. It interprets `interval` as seconds from local midnight at window start and expects an ISO date by default. Use `--date-format` to match other date formats. Verify source units, cadence and error codes for the chosen detector. The trainer treats blank, 0, 0.0, false, NA, NaN and null as clear error flags.

The research candidate uses current and lagged flow, local minute of day and weekday. The target is observed speed in km/h exactly 30 minutes after the input window ends. Training requires at least ten usable dates, joins by observation time across gaps and evaluates later dates. Each run writes `candidate.joblib` and `report.json` into a new directory.

### Reproduce the Torino dashboard

The following commands train the same fixed candidate in a fresh directory and regenerate the frontend summary. The exporter checks the source hash, partition sizes and validation errors against the saved trial. Raw measurements, local Parquet extracts and experiment directories stay outside Git. The website includes only the trial metadata and hourly validation aggregates.

```powershell
$source = "$env:USERPROFILE\Downloads\utd19_u.csv"
$run = ".\ml\runs\utd19_torino_2499_$(Get-Date -Format yyyyMMdd_HHmmss)"
.\.venv\Scripts\python.exe -m ml.train_speed $source --city torino --detector 2499 --validation-only --out $run
.\.venv\Scripts\python.exe -m ml.export_dashboard $source $run
```

### Repeat the local checks

With the emulator running, use the following commands in a second terminal. The fixture has 13 invented rows across three city/detector pairs. The tests also generate a temporary ten-day series for the offline training check.

```powershell
$env:FIRESTORE_EMULATOR_HOST = "127.0.0.1:8085"
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe -m ml.train_speed .\ml\sample_data\synthetic_traffic.csv --profile
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
```

## Project layout

- `frontend/` contains the React dashboard, its Torino validation summary and locally bundled font assets.
- `backend/` serves the health check and Firestore road readings.
- `ml/` contains DuckDB selection, offline speed training and the validation dashboard exporter.
- `tests/` covers the backend and offline training pipeline. Frontend tests live in `frontend/test/`.
- `docs/` contains earlier project and team planning notes. Emergency routing and ESP32 firmware are planned work.
