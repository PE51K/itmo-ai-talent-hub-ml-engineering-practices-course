"""Fit the chosen model of MODELS on data/prepared/ and save the model and test metrics."""

import json
import pickle
import platform
from pathlib import Path

import pandas as pd
import sklearn
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

from src.prepare import PREPARED

ARTIFACTS = Path("artifacts")
TARGET = "quality"
TEST_SIZE = 0.2
SEED = 42
# The runs of src.experiments, compared in reports/hw-3.md: the model of HW1 and two changes of it.
MODELS = {
    "baseline": {"model": "ridge", "degree": 1, "alpha": 1.0},
    "ridge-degree-2": {"model": "ridge", "degree": 2, "alpha": 1.0},
    "random-forest": {"model": "random_forest", "n_estimators": 100},
}
# Lowest mean 5-fold CV RMSE in artifacts/experiments.json; reports/hw-3.md explains the choice.
CHOSEN = "random-forest"


def build(params):
    if params["model"] == "random_forest":
        return RandomForestRegressor(
            n_estimators=params["n_estimators"], random_state=SEED, n_jobs=-1
        )
    return make_pipeline(
        PolynomialFeatures(params["degree"], include_bias=False),
        StandardScaler(),
        Ridge(alpha=params["alpha"]),
    )


def split(data):
    return train_test_split(
        data.drop(columns=TARGET), data[TARGET], test_size=TEST_SIZE, random_state=SEED
    )


def scores(y_true, y_pred):
    return {
        "rmse": round(root_mean_squared_error(y_true, y_pred), 4),
        "mae": round(mean_absolute_error(y_true, y_pred), 4),
        "r2": round(r2_score(y_true, y_pred), 4),
    }


def environment():
    return {
        "python": platform.python_version(),
        "pandas": pd.__version__,
        "scikit-learn": sklearn.__version__,
        "platform": platform.platform(),
    }


def main():
    x_train, x_test, y_train, y_test = split(pd.read_csv(PREPARED))
    model = build(MODELS[CHOSEN]).fit(x_train, y_train)
    mean = DummyRegressor().fit(x_train, y_train)

    metrics = {
        "params": {"test_size": TEST_SIZE, "seed": SEED, "run": CHOSEN, **MODELS[CHOSEN]},
        "n_train": len(x_train),
        "n_test": len(x_test),
        "test": scores(y_test, model.predict(x_test)),
        "test_train_mean": scores(y_test, mean.predict(x_test)),
        "env": environment(),
    }
    ARTIFACTS.mkdir(exist_ok=True)
    with (ARTIFACTS / "model.pkl").open("wb") as f:
        pickle.dump(model, f)
    (ARTIFACTS / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    print(f"Saved {ARTIFACTS}/model.pkl and {ARTIFACTS}/metrics.json")
    print(f"{CHOSEN}, {len(x_train)} training rows, {len(x_test)} test rows: {metrics['test']}")
    print(f"Training mean on the same test rows: {metrics['test_train_mean']}")


if __name__ == "__main__":
    main()
