from contextlib import asynccontextmanager

import mlflow
import pandas as pd
from fastapi import FastAPI
from pydantic import BaseModel, Field, NaiveDatetime

from features import FEATURES, add_features

MODEL_NAME = "taxi-duration"
MODEL_ALIAS = "production"

state = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    client = mlflow.MlflowClient()
    version = client.get_model_version_by_alias(MODEL_NAME, MODEL_ALIAS).version
    state["model"] = mlflow.sklearn.load_model(f"models:/{MODEL_NAME}/{version}")
    state["version"] = version
    yield


app = FastAPI(title="Taxi duration", lifespan=lifespan)


class Trip(BaseModel):
    pickup_location: int = Field(ge=1, le=265, description="Pickup zone ID")
    dropoff_location: int = Field(ge=1, le=265, description="Dropoff zone ID")
    distance_miles: float = Field(gt=0, le=200)
    pickup_time: NaiveDatetime = Field(description="New York local time")


@app.get("/health")
def health():
    return {"status": "ok", "model_version": state["version"]}


@app.post("/predict")
def predict(trip: Trip):
    df = pd.DataFrame(
        {
            "PULocationID": [trip.pickup_location],
            "DOLocationID": [trip.dropoff_location],
            "trip_distance": [trip.distance_miles],
            "lpep_pickup_datetime": [pd.Timestamp(trip.pickup_time)],
        }
    )
    minutes = state["model"].predict(add_features(df)[FEATURES])[0]
    return {
        "duration_minutes": round(float(minutes), 1),
        "model_version": state["version"],
    }
