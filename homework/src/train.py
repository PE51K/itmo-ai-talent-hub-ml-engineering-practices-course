"""Fit the model of the train section of params.yaml on the training split and save it."""

import pickle
import platform
from pathlib import Path

import pandas as pd
import sklearn
import yaml
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

from src.prepare import PREPARED

PARAMS = yaml.safe_load(Path("params.yaml").read_text())
ARTIFACTS = Path("artifacts")
MODEL = ARTIFACTS / "model.pkl"
TARGET = "quality"
TEST_SIZE = PARAMS["split"]["test_size"]
SEED = PARAMS["split"]["seed"]


def build(params):
    kwargs = {k: v for k, v in params.items() if k != "model"}
    if params["model"] == "random_forest":
        return RandomForestRegressor(**kwargs, random_state=SEED, n_jobs=-1)
    if params["model"] == "ridge":
        degree = kwargs.pop("degree")
        return make_pipeline(
            PolynomialFeatures(degree, include_bias=False), StandardScaler(), Ridge(**kwargs)
        )
    raise ValueError(f"model {params['model']!r} in params.yaml: expected random_forest or ridge")


def split(data):
    return train_test_split(
        data.drop(columns=TARGET), data[TARGET], test_size=TEST_SIZE, random_state=SEED
    )


def environment():
    return {
        "python": platform.python_version(),
        "pandas": pd.__version__,
        "scikit-learn": sklearn.__version__,
        "platform": platform.platform(),
    }


def main():
    x_train, _, y_train, _ = split(pd.read_csv(PREPARED))
    model = build(PARAMS["train"]).fit(x_train, y_train)
    ARTIFACTS.mkdir(exist_ok=True)
    with MODEL.open("wb") as f:
        pickle.dump(model, f)
    print(f"Saved {MODEL}: {PARAMS['train']} fit on {len(x_train)} training rows")


if __name__ == "__main__":
    main()
