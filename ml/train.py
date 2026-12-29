import argparse

import mlflow
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split

from features import FEATURES, load_month

parser = argparse.ArgumentParser()
parser.add_argument("--month", default="2025-01")
args = parser.parse_args()

X, y = load_month(args.month)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

mlflow.set_experiment("taxi-duration")
with mlflow.start_run():
    model = HistGradientBoostingRegressor(random_state=42).fit(X_train, y_train)
    mae = mean_absolute_error(y_test, model.predict(X_test))
    print(f"MAE: {mae:.2f} min")

    mlflow.log_params(
        {"month": args.month, "rows": len(X), "features": ",".join(FEATURES)}
    )
    mlflow.log_metric("mae", mae)
    mlflow.sklearn.log_model(
        model,
        name="model",
        registered_model_name="taxi-duration",
        skops_trusted_types=[
            "sklearn.ensemble._hist_gradient_boosting.predictor.TreePredictor"
        ],
    )
