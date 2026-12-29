import argparse

import mlflow
from sklearn.metrics import mean_absolute_error

from features import load_month

MODEL_NAME = "taxi-duration"

parser = argparse.ArgumentParser()
parser.add_argument("--model", default="production", help="version number or alias")
parser.add_argument("--months", nargs="+", required=True, help="e.g. 2025-02 2025-03")
args = parser.parse_args()

client = mlflow.MlflowClient()
if args.model.isdigit():
    version = client.get_model_version(MODEL_NAME, args.model)
else:
    version = client.get_model_version_by_alias(MODEL_NAME, args.model)

model = mlflow.sklearn.load_model(f"models:/{MODEL_NAME}/{version.version}")
trained_on = client.get_run(version.run_id).data.params["month"]
print(f"Model: version {version.version}, trained on {trained_on}")

mlflow.set_experiment("taxi-evaluation")
with mlflow.start_run(run_name=f"v{version.version}"):
    mlflow.log_params(
        {
            "model_version": version.version,
            "trained_on": trained_on,
            "months": ",".join(args.months),
        }
    )
    for month in args.months:
        X, y = load_month(month)
        mae = mean_absolute_error(y, model.predict(X))
        note = " (training month!)" if month == trained_on else ""
        print(f"{month}  MAE: {mae:.2f} min{note}")
        mlflow.log_metric(f"mae_{month}", mae)
