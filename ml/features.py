import pandas as pd

URL = "https://d37ci6vzurychx.cloudfront.net/trip-data/green_tripdata_{}.parquet"
FEATURES = ["PULocationID", "DOLocationID", "trip_distance", "hour"]


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    return df.assign(hour=df["lpep_pickup_datetime"].dt.hour)


def load_month(month: str) -> tuple[pd.DataFrame, pd.Series]:
    df = add_features(pd.read_parquet(URL.format(month)))
    trip_time = df["lpep_dropoff_datetime"] - df["lpep_pickup_datetime"]
    duration = trip_time.dt.total_seconds() / 60
    valid = duration.between(1, 60)
    return df.loc[valid, FEATURES], duration[valid]
