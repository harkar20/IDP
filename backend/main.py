from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import joblib
import pandas as pd

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load the saved model and encoders once, when the server starts
model = joblib.load("../ml/congestion_model.pkl")
encoders = joblib.load("../ml/encoders.pkl")

@app.get("/")
def home():
    return {"message": "STIP backend is running!"}

# This defines what an "order" must look like
class CongestionRequest(BaseModel):
    area: str
    road: str
    weather: str
    incidents: int

@app.post("/predict-congestion")
def predict_congestion(request: CongestionRequest):
    # Convert text inputs into the same numbers the model was trained on
    area_encoded = encoders['Area Name'].transform([request.area])[0]
    road_encoded = encoders['Road/Intersection Name'].transform([request.road])[0]
    weather_encoded = encoders['Weather Conditions'].transform([request.weather])[0]

    # Build the input in the exact same column order as training
    input_data = pd.DataFrame([[area_encoded, road_encoded, weather_encoded, request.incidents]],
                               columns=['Area Name', 'Road/Intersection Name', 'Weather Conditions', 'Incident Reports'])

    prediction = model.predict(input_data)[0]

    return {"predicted_congestion_level": round(float(prediction), 2)}