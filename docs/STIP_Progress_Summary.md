# STIP Project — Progress Summary (For Team)

> Historical progress notes. The [project README](../README.md) describes the current dashboard, services and training workflow.

This document explains everything done so far, in the order it happened, so everyone understands the current state and the reasoning behind each decision — not just the final result.

---

## 1. Project Recap

**STIP (Smart Traffic Intelligence Platform)** predicts short-term road congestion using ML + historical data, and helps route emergency vehicles around traffic. It's supplemented by low-cost ESP32 IoT sensors for real, first-party data.

Three modules: **User Module**, **Emergency Module**, **Admin Dashboard** — all planned to sit on top of one shared ML prediction engine.

---

## 2. Dataset Research & Validation

Before writing any code, we validated whether usable traffic data actually exists for our target cities.

- **Checked Chennai/Vellore first** — found only scattered government infrastructure data (road inventories, bus routes), nothing with timestamped congestion levels. Not usable for prediction.
- **UTD19 detector coverage** is checked locally with DuckDB. The Torino trial used five-minute readings from detector `2499` across 21 usable dates.

---

## 3. Offline speed forecasting

The UTD19 candidate predicts average speed in km/h 30 minutes ahead from recent flow, time of day and weekday. The trial compared validation error against typical speeds from the training period and reserved the final dates for testing. See the [UTD19 training instructions](../README.md#prepare-utd19-locally-with-duckdb).

---

## 4. GitHub Repository Setup

Repo: **IDP** (public). All team members added as collaborators.

**Folder structure:**
```
/frontend    → React app
/backend     → FastAPI server
/ml          → Dataset, model training script, saved model files
/iot         → ESP32 firmware (not started yet)
/docs        → Project report, references
```

Added a proper `.gitignore` (excludes node_modules, Python cache, env secrets, most CSVs) and a full README describing the project, tech stack, and team roles.

---

## 5. Backend (FastAPI) — Built and Working

Located in `/backend/main.py`. Currently has:

1. **`GET /`** — basic health check, confirms server is alive
2. **`POST /traffic/readings` & `GET /roads/{road}/readings`** — stores and retrieves five-minute road sensor windows via the local Firestore emulator.

**CORS** was configured (`CORSMiddleware`) to explicitly allow requests from our frontend's local address — without this, browsers block frontend-to-backend requests by default for security reasons.

Run it with: `cd backend` → `uvicorn main:app --reload` → runs on `http://127.0.0.1:8000`
Test it directly at: `http://127.0.0.1:8000/docs` (FastAPI's built-in interactive test page)

---

## 6. Frontend (React + Vite) — Built and Connected

Set up using Vite in `/frontend`. Displays the Torino UTD19 30-minute speed forecast validation dashboard and a road readings lookup connected to the FastAPI backend.

Run it with: `cd frontend` → `npm run dev` → runs on `http://localhost:5173`

**Confirmed working end-to-end**: clicking the button in the browser successfully triggers a real prediction from our trained model and displays it live.

---

## 7. Current Status vs. Original Plan

| Item | Status |
|---|---|
| Data validated | ✅ Done |
| Baseline + ML model comparison | ✅ Done |
| GitHub repo organized | ✅ Done |
| Backend API serving predictions | ✅ Done |
| Frontend connected to backend | ✅ Done (minimal test UI) |
| Real input form (dropdowns, not hardcoded) | ⬜ Next |
| Map integration (Leaflet/OpenStreetMap) | ⬜ Not started |
| Emergency routing module | ⬜ Not started |
| Admin dashboard / heatmaps | ⬜ Not started |
| Database (PostgreSQL) | ⬜ Not started |
| IoT sensors (ESP32) | ⬜ Not started |

**Bottom line**: the core UTD19 offline speed-forecasting pipeline, validation dashboard, and local road-readings API are in place and tested. What's left is building out live model serving, routing, and hardware integration on top of this foundation.

---

## 8. How to Run Everything Locally (For Any Teammate)

1. Clone the repo: `git clone <repo-url>`
2. Backend: `cd backend` → `pip install fastapi uvicorn joblib scikit-learn pandas` → `uvicorn main:app --reload`
3. Frontend (separate terminal): `cd frontend` → `npm install` → `npm run dev`
4. Open `http://localhost:5173` in your browser — both servers must be running at the same time
