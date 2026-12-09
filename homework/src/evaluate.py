"""Score the model of src.train on the test split and write artifacts/metrics.json."""

import json
import pickle

import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error

from src.prepare import PREPARED
from src.train import ARTIFACTS, MODEL, environment, split

METRICS = ARTIFACTS / "metrics.json"


def scores(y_true, y_pred):
    return {
        "rmse": round(root_mean_squared_error(y_true, y_pred), 4),
        "mae": round(mean_absolute_error(y_true, y_pred), 4),
        "r2": round(r2_score(y_true, y_pred), 4),
    }


def main():
    x_train, x_test, y_train, y_test = split(pd.read_csv(PREPARED))
    with MODEL.open("rb") as f:
        model = pickle.load(f)
    mean = DummyRegressor().fit(x_train, y_train)

    metrics = {
        "n_train": len(x_train),
        "n_test": len(x_test),
        "test": scores(y_test, model.predict(x_test)),
        "test_train_mean": scores(y_test, mean.predict(x_test)),
        "env": environment(),
    }
    METRICS.write_text(json.dumps(metrics, indent=2) + "\n")
    print(f"Saved {METRICS}")
    print(f"Model on {len(x_test)} test rows: {metrics['test']}")
    print(f"Training mean on the same rows: {metrics['test_train_mean']}")


if __name__ == "__main__":
    main()
