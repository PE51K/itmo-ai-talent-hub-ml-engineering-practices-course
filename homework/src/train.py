"""Fit ridge regression of wine quality on data/raw/ and save the model and test metrics."""

import json
import pickle
import platform
from pathlib import Path

import pandas as pd
import sklearn
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.get_data import RAW

ARTIFACTS = Path("artifacts")
TARGET = "quality"
TEST_SIZE = 0.2
SEED = 42
ALPHA = 1.0


def load():
    frames = [pd.read_csv(p, sep=";").assign(is_red=int(c == "red")) for c, p in RAW.items()]
    return pd.concat(frames, ignore_index=True)


def scores(y_true, y_pred):
    return {
        "rmse": round(root_mean_squared_error(y_true, y_pred), 4),
        "mae": round(mean_absolute_error(y_true, y_pred), 4),
        "r2": round(r2_score(y_true, y_pred), 4),
    }


def main():
    data = load()
    x_train, x_test, y_train, y_test = train_test_split(
        data.drop(columns=TARGET), data[TARGET], test_size=TEST_SIZE, random_state=SEED
    )
    model = make_pipeline(StandardScaler(), Ridge(alpha=ALPHA)).fit(x_train, y_train)
    mean = DummyRegressor().fit(x_train, y_train)

    metrics = {
        "params": {"test_size": TEST_SIZE, "seed": SEED, "alpha": ALPHA},
        "n_train": len(x_train),
        "n_test": len(x_test),
        "test": scores(y_test, model.predict(x_test)),
        "test_train_mean": scores(y_test, mean.predict(x_test)),
        "env": {
            "python": platform.python_version(),
            "pandas": pd.__version__,
            "scikit-learn": sklearn.__version__,
            "platform": platform.platform(),
        },
    }
    ARTIFACTS.mkdir(exist_ok=True)
    with (ARTIFACTS / "model.pkl").open("wb") as f:
        pickle.dump(model, f)
    (ARTIFACTS / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    print(f"Saved {ARTIFACTS}/model.pkl and {ARTIFACTS}/metrics.json")
    print(f"Ridge, {len(x_train)} training rows, {len(x_test)} test rows: {metrics['test']}")
    print(f"Training mean on the same test rows: {metrics['test_train_mean']}")


if __name__ == "__main__":
    main()
