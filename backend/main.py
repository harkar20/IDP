from typing import Annotated

from fastapi import FastAPI, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from google.api_core.exceptions import GoogleAPICallError

if __package__:
    from . import traffic_store
else:  # Existing "uvicorn main:app" command inside backend/
    import traffic_store

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "STIP backend is running!"}


@app.exception_handler(traffic_store.EmulatorConfigurationError)
async def emulator_unconfigured(request, exc):
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.exception_handler(GoogleAPICallError)
async def firestore_unavailable(request, exc):
    return JSONResponse(status_code=503, content={"detail": "Cannot access the local Firestore emulator."})


@app.exception_handler(traffic_store.ConflictingReading)
async def reading_conflict(request, exc):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.post("/traffic/readings", status_code=201, responses={200: {"description": "Identical retry"}})
def submit_reading(reading: traffic_store.Reading, response: Response):
    created = traffic_store.save_window(traffic_store.local_client(), reading)
    response.status_code = 201 if created else 200
    return {"created": created}


@app.get("/roads/{road}/readings")
def road_history(road: traffic_store.Identifier, limit: Annotated[int, Query(ge=1, le=288)] = 12):
    """Most recent completed windows on this road, newest first."""
    return traffic_store.read_latest(traffic_store.local_client(), road, limit)
