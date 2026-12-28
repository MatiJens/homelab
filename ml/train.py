import argparse
import mlflow
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split

URL = "https://d37ci6vzurychx.cloudfront.net/trip-data/green_tripdata_{}.parquet"
FEATURES = ["PULocationID", "DOLocationID", "trip_distance", "hour"]

parser = argparse.ArgumentParser()
parser.add_argument("--month", default="2025-01")
parser.add_argument("--output", default="models/model.joblib")
args = parser.parse_args()

df = pd.read_parquet(URL.format(args.month))
pickup = df["lpep_pickup_datetime"]
df["duration"] = (df["lpep_dropoff_datetime"] - pickup).dt.total_seconds() / 60
df["hour"] = pickup.dt.hour
df = df[df["duration"].between(1, 60)]

X_train, X_test, y_train, y_test = train_test_split(
    df[FEATURES], df["duration"], test_size=0.2, random_state=42
)
mlflow.set_experiment("taxi-duration")
with mlflow.start_run():
    model = HistGradientBoostingRegressor(random_state=42).fit(X_train, y_train)
    mae = mean_absolute_error(y_test, model.predict(X_test))
    print(f"MAE: {mae:.2f} min")

    mlflow.log_params({"month": args.month, "rows": len(df)})
    mlflow.log_metric("mae", mae)
    mlflow.sklearn.log_model(
    model,
    name="model",
    registered_model_name="taxi-duration",
    skops_trusted_types=[
        "sklearn.ensemble._hist_gradient_boosting.predictor.TreePredictor"
    ],
)
