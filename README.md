# STIP — Smart Traffic Intelligence Platform

AI-based predictive traffic management and emergency response system, using machine learning, geospatial routing, and low-cost IoT roadside sensors — built as a semester project.

## What it does
- Predicts short-term road congestion using historical + live sensor data
- Computes and dynamically updates priority routes for emergency vehicles
- Provides an authority-facing dashboard with congestion/accident heatmaps
- Collects real vehicle-count and weather data via self-built ESP32 roadside units

## Tech Stack
| Layer | Technology |
|---|---|
| Frontend | React.js |
| Backend | FastAPI (Python) |
| Database | PostgreSQL |
| Machine Learning | Python, Pandas, Scikit-learn |
| Maps | OpenStreetMap + Leaflet |
| Routing | OSRM |
| Hardware | ESP32, IR/ultrasonic sensors, DHT11 |
| Deployment | Docker + Render/Railway |

## Repo Structure
```
/frontend    → React app
/backend     → FastAPI server + API routes
/ml          → Dataset, notebooks, model training scripts
/iot         → ESP32 firmware + sensor code
/docs        → Project report, diagrams, references
```

## Team
| Member | Responsibility |
|---|---|
| Student 1 | Frontend (React) |
| Student 2 | Backend APIs (FastAPI) |
| Student 3 | Machine Learning models |
| Student 4 | Database + routing (PostgreSQL, OSRM) |
| Student 5 | ESP32 + sensors + IoT integration |

## Getting Started
Each subfolder will have its own setup instructions as it's built out. Start here:
1. Clone the repo
2. `cd ml` and follow the ML setup steps (dataset + baseline model)
3. `cd backend` / `cd frontend` for the app once ready

## Status
🚧 Phase 1 — in progress
