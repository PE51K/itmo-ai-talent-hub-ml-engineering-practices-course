"""Log the parameters, metrics, and model of the last `dvc repro` as one MLflow run."""

import hashlib
import json
import os
import pickle
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import mlflow
import numpy as np
import pandas as pd
from mlflow import MlflowClient
from mlflow.entities import Metric, Param, RunTag

from src.evaluate import METRICS
from src.experiments import EXPERIMENT, TRUSTED_TYPES, data_version, git
from src.get_data import URL
from src.prepare import PREPARED
from src.train import MODEL, PARAMS, SEED, TARGET, TEST_SIZE, split

# GitLab links a run to the CI job whose ID is in the tag gitlab.CI_JOB_ID.
CI_TAGS = {
    "CI_JOB_ID": "gitlab.CI_JOB_ID",
    "CI_JOB_URL": "ci_job_url",
    "CI_PIPELINE_URL": "ci_pipeline_url",
}


def record():
    """Return the parameters, metrics, tags, and dataset of the last DVC run."""
    data = pd.read_csv(PREPARED)
    md5 = hashlib.md5(PREPARED.read_bytes()).hexdigest()
    metrics = json.loads(METRICS.read_text())
    dataset = {
        "name": "UCI Wine Quality",
        "source": URL,
        "license": "CC BY 4.0",
        "version": data_version(md5),
        "file": str(PREPARED),
        "md5": md5,
        "rows": len(data),
        "red": int(data["is_red"].sum()),
        "features": [c for c in data.columns if c != TARGET],
        "target": TARGET,
    }
    tags = {
        "data_version": dataset["version"],
        "data_md5": md5,
        "git_commit": git("rev-parse", "HEAD"),
    }
    return {
        "params": {
            "test_size": TEST_SIZE,
            "seed": SEED,
            "n_train": metrics["n_train"],
            "n_test": metrics["n_test"],
        }
        | PARAMS["train"],
        "metrics": {f"test_{k}": v for k, v in metrics["test"].items()}
        | {f"train_mean_test_{k}": v for k, v in metrics["test_train_mean"].items()},
        "tags": tags | {tag: os.environ[var] for var, tag in CI_TAGS.items() if var in os.environ},
        "dataset": dataset,
    }


def log(run_id, rec, model_uri):
    """Log rec, metrics.json, and the model to run_id, then reload the model from model_uri."""
    client = MlflowClient()
    now = int(time.time() * 1000)
    tags = rec["tags"].copy()
    job_id = tags.pop("gitlab.CI_JOB_ID", None)
    client.log_batch(
        run_id,
        metrics=[Metric(k, v, now, 0) for k, v in rec["metrics"].items()],
        params=[Param(k, str(v)) for k, v in rec["params"].items()],
        tags=[RunTag(k, v) for k, v in tags.items()],
    )
    # GitLab links the run to the job on set_tag of gitlab.CI_JOB_ID, not on log_batch.
    if job_id:
        client.set_tag(run_id, "gitlab.CI_JOB_ID", job_id)
    client.log_dict(run_id, rec["dataset"], "dataset.json")
    client.log_artifact(run_id, str(METRICS))
    x_train, x_test, _, _ = split(pd.read_csv(PREPARED))
    model = pickle.loads(MODEL.read_bytes())
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "model"
        mlflow.sklearn.save_model(
            model, path, input_example=x_train.head(5), skops_trusted_types=TRUSTED_TYPES
        )
        # GitLab stores run artifacts flat, without folders, and save_model writes only files.
        for file in sorted(path.iterdir()):
            client.log_artifact(run_id, str(file))
    with TemporaryDirectory() as tmp:
        restored = mlflow.sklearn.load_model(
            mlflow.artifacts.download_artifacts(model_uri, dst_path=tmp)
        )
        if not np.array_equal(restored.predict(x_test), model.predict(x_test)):
            raise RuntimeError(f"The model at {model_uri} predicts differently from {MODEL}")


def main():
    rec = record()
    mlflow.set_experiment(EXPERIMENT)
    with mlflow.start_run(run_name=PARAMS["train"]["model"]) as run:
        log(run.info.run_id, rec, f"runs:/{run.info.run_id}/")
    print(f"Logged run {run.info.run_id} of experiment {EXPERIMENT} to {mlflow.get_tracking_uri()}")
    print(f"Params: {rec['params']}")
    print(f"Metrics: {rec['metrics']}")
    print(f"Tags: {rec['tags']}")


if __name__ == "__main__":
    main()
