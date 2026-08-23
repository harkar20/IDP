# STIP Project — Progress Summary (For Team)

This document explains everything done so far, in the order it happened, so everyone understands the current state and the reasoning behind each decision — not just the final result.

---

## 1. Project Recap

**STIP (Smart Traffic Intelligence Platform)** predicts short-term road congestion using ML + historical data, and helps route emergency vehicles around traffic. It's supplemented by low-cost ESP32 IoT sensors for real, first-party data.

Three modules: **User Module**, **Emergency Module**, **Admin Dashboard** — all planned to sit on top of one shared ML prediction engine.

---

## 2. Dataset Research & Validation

Before writing any code, we validated whether usable traffic data actually exists for our target cities.

- **Checked Chennai/Vellore first** — found only scattered government infrastructure data (road inventories, bus routes), nothing with timestamped congestion levels. Not usable for prediction.
- **Switched to Bengaluru** — found a solid Kaggle dataset: *"Bangalore's Traffic Pulse"*.

### Dataset details
- **8,936 rows, 16 columns**
- Covers **8 areas** (Indiranagar, Koramangala, Whitefield, M.G. Road, Hebbal, Jayanagar, Yeshwanthpur, Electronic City) and their key roads/intersections
- Columns include: Date, Area, Road, Traffic Volume, Average Speed, Congestion Level, Weather, Incident Reports, Road Capacity Utilization, Public Transport Usage, Parking Usage, Pedestrian Count, Roadwork status
- **Zero missing values** — very clean

### Key findings from exploring the data (important — affects our claims)
1. **No time-of-day data** — only one row per road per day. This means we **cannot** literally predict "congestion in the next 30-60 minutes" from this dataset alone, as originally planned. We've reframed this: the historical dataset predicts *general daily patterns per road*; **live real-time granularity will come from our own IoT sensors**, not this dataset.
2. **Day-of-week has almost no effect** (Monday ~81.4 vs Friday ~80.3 — basically flat). Not a useful feature.
3. **Weather has almost no effect** (spread of only ~2 points across Clear/Rain/Fog/Windy). Weak feature, kept only as a minor input.
4. **Area/Road is the strongest signal** — huge spread from Electronic City (~54) to Koramangala (~94), and Silk Board Junction (~54) to Sony World Junction (~94).
5. **Red flag**: Silk Board Junction — famously one of Bengaluru's *worst* traffic junctions in real life — shows up as one of the *least* congested in this dataset. This strongly suggests the dataset's congestion values are partly synthetic/randomly generated, not fully real-world sensor data.

### Decision: Keep the dataset, adjust the story
We decided **not** to keep hunting for a "perfect" dataset (diminishing returns, most free datasets have similar issues). Instead:
- Use this dataset to learn *location-based patterns*
- Be honest in the report that day-of-week/weather signal is weak *in this dataset*
- Let our own IoT sensor data carry the "real-world credibility" for the real-time layer

---

## 3. Baseline Modeling (Proving the ML Actually Works)

**Why we did this**: before trusting any "smart" model's accuracy, we need a dumb reference point to compare against — otherwise we can't tell if the ML model is actually learning anything.

We split data 80% (train) / 20% (test) and tested three approaches, measuring **MAE (Mean Absolute Error)** — average "how wrong" each prediction was, in congestion points out of 100:

| Model | MAE | Notes |
|---|---|---|
| **Guesser 1** — always predict the overall average (80.7) | **19.84** | Dumbest possible baseline; knows nothing |
| **Guesser 2** — predict each road's own historical average | **15.80** | Confirms road identity is a strong signal |
| **Guesser 3 (first attempt)** — Random Forest with ALL features | **2.88** | ⚠️ Looked great but was **fake** — see below |
| **Guesser 3 (corrected)** — Random Forest, leak-free features only | **14.06** | ✅ Real, honest result |

### Important catch: data leakage
The first Random Forest attempt used features like *Average Speed* and *Road Capacity Utilization* — but these are essentially **derived from congestion itself** (a road at 95% capacity utilization is congestion, almost by definition). Including them let the model "cheat" by seeing the answer disguised as an input. We removed these and re-trained using only genuinely independent features: **Area, Road, Weather, Incident Reports**.

**Final honest result: our ML model (MAE 14.06) modestly beats the road-average baseline (MAE 15.80)** — about an 11% improvement. This is a legitimate, defensible number for the report — much better than presenting the fake 2.88, which wouldn't survive scrutiny.

**Files produced**: `ml/baselinemodel.py`, `ml/congestion_model.pkl` (saved trained model), `ml/encoders.pkl` (saved text-to-number converters, required to reuse the model later)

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
2. **`POST /predict-congestion`** — the real endpoint. Accepts:
   ```json
   { "area": "Koramangala", "road": "Sony World Junction", "weather": "Rain", "incidents": 1 }
   ```
   Loads the saved model + encoders, converts inputs to the right format, and returns:
   ```json
   { "predicted_congestion_level": 88.65 }
   ```

**CORS** was configured (`CORSMiddleware`) to explicitly allow requests from our frontend's local address — without this, browsers block frontend-to-backend requests by default for security reasons.

Run it with: `cd backend` → `uvicorn main:app --reload` → runs on `http://127.0.0.1:8000`
Test it directly at: `http://127.0.0.1:8000/docs` (FastAPI's built-in interactive test page)

---

## 6. Frontend (React + Vite) — Built and Connected

Set up using Vite in `/frontend`. Currently a minimal test page (`App.jsx`) with:
- A "Get Prediction" button
- On click, sends a (currently hardcoded) request to the backend's `/predict-congestion` endpoint
- Displays the returned congestion number on screen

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

**Bottom line**: the riskiest, most uncertain part — proving the full pipeline (data → model → API → website) actually works — is done and confirmed working. What's left is mostly building out more features on top of this proven foundation.

---

## 8. How to Run Everything Locally (For Any Teammate)

1. Clone the repo: `git clone <repo-url>`
2. Backend: `cd backend` → `pip install fastapi uvicorn joblib scikit-learn pandas` → `uvicorn main:app --reload`
3. Frontend (separate terminal): `cd frontend` → `npm install` → `npm run dev`
4. Open `http://localhost:5173` in your browser — both servers must be running at the same time
