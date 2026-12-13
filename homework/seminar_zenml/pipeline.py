"""Split the data, train one model of params.yaml, and score it, as a ZenML pipeline."""

import argparse
import hashlib
from typing import Annotated

import pandas as pd
from sklearn.base import BaseEstimator
from zenml import log_metadata, pipeline, save_artifact, step
from zenml.client import Client
from zenml.config import DockerSettings
from zenml.integrations.pandas.materializers.pandas_materializer import PandasMaterializer

from src.evaluate import scores
from src.prepare import PREPARED
from src.train import PARAMS, build, split

# Used only by orchestrators that run steps in containers; the local orchestrator ignores it.
DOCKER = DockerSettings(pyproject_path="seminar_zenml/pyproject.toml")


@step
def split_data(
    data: pd.DataFrame,
) -> tuple[
    Annotated[pd.DataFrame, "x_train"],
    Annotated[pd.DataFrame, "x_test"],
    Annotated[pd.Series, "y_train"],
    Annotated[pd.Series, "y_test"],
]:
    # ZenML counts the outputs by the tuple in the return statement.
    x_train, x_test, y_train, y_test = split(data)
    return x_train, x_test, y_train, y_test


@step
def train_model(
    x_train: pd.DataFrame, y_train: pd.Series, params: dict
) -> Annotated[BaseEstimator, "model"]:
    return build(params).fit(x_train, y_train)


@step
def evaluate_model(
    model: BaseEstimator, x_test: pd.DataFrame, y_test: pd.Series
) -> Annotated[dict, "metrics"]:
    metrics = scores(y_test, model.predict(x_test))
    log_metadata(metadata=metrics)
    return metrics


@pipeline(settings={"docker": DOCKER})
def wine_quality(data_version: str, params: dict):
    data = Client().get_artifact_version("wine", version=data_version)
    x_train, x_test, y_train, y_test = split_data(data)
    model = train_model(x_train, y_train, params)
    evaluate_model(model, x_test, y_test)


def save_data():
    """Save data/prepared/wine.csv as the artifact wine once, versioned by its MD5 from dvc.lock."""
    md5 = hashlib.md5(PREPARED.read_bytes()).hexdigest()
    if not Client().list_artifact_versions(artifact="wine", version=md5).items:
        # Outside a step ZenML falls back to cloudpickle unless the materializer is given.
        save_artifact(
            pd.read_csv(PREPARED), name="wine", version=md5, materializer=PandasMaterializer
        )
    return md5


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=PARAMS["experiments"], default="random-forest")
    parser.add_argument("--no-cache", action="store_true", help="run every step again")
    args = parser.parse_args()
    run = wine_quality.with_options(
        run_name=f"{args.model}_{{date}}_{{time}}", enable_cache=not args.no_cache
    )
    run(data_version=save_data(), params=PARAMS["experiments"][args.model])


if __name__ == "__main__":
    main()
