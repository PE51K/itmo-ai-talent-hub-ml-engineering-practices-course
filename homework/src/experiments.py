"""Train each model of the experiments section of params.yaml on one split, log it to MLflow."""

import hashlib
import json
import statistics
import subprocess
import time

import mlflow
import pandas as pd
from sklearn.model_selection import KFold, cross_validate

from src.evaluate import scores
from src.prepare import PREPARED
from src.train import ARTIFACTS, PARAMS, SEED, TARGET, TEST_SIZE, build, environment, split

EXPERIMENT = "wine-quality"
FOLDS = 5
# The scorers return negated errors, so that greater is better.
CV_SCORING = {"rmse": "neg_root_mean_squared_error", "max_error": "neg_max_error"}
# skops loads only reviewed types; the trees of a random forest are not on its default list.
TRUSTED_TYPES = ["sklearn.tree._tree.Tree"]


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.strip()


def data_version(md5):
    """Return the data-v* tag whose dvc.lock lists md5 for data/prepared/wine.csv."""
    for tag in git("tag", "--list", "data-v*").split():
        if md5 in git("show", f"{tag}:./dvc.lock"):
            return tag
    return "untagged"


def main():
    data = pd.read_csv(PREPARED)
    x_train, x_test, y_train, y_test = split(data)
    md5 = hashlib.md5(PREPARED.read_bytes()).hexdigest()
    tags = {
        "data_version": data_version(md5),
        "data_md5": md5,
        "git_commit": git("rev-parse", "HEAD"),
        "git_dirty": str(bool(git("status", "--porcelain", "."))).lower(),
    }
    split_params = {
        "test_size": TEST_SIZE,
        "seed": SEED,
        "n_train": len(x_train),
        "n_test": len(x_test),
        "cv_folds": FOLDS,
    }
    dataset = mlflow.data.from_pandas(
        data, source=str(PREPARED), targets=TARGET, name=tags["data_version"]
    )
    folds = KFold(FOLDS, shuffle=True, random_state=SEED)

    mlflow.set_experiment(EXPERIMENT)
    runs = {}
    for name, params in PARAMS["experiments"].items():
        with mlflow.start_run(run_name=name) as run:
            model = build(params)
            cv = cross_validate(model, x_train, y_train, cv=folds, scoring=CV_SCORING)
            cv = {k: [round(-float(v), 4) for v in cv[f"test_{k}"]] for k in CV_SCORING}
            start = time.perf_counter()
            model.fit(x_train, y_train)
            fit_seconds = time.perf_counter() - start
            metrics = {
                "cv_rmse_mean": round(statistics.fmean(cv["rmse"]), 4),
                "cv_rmse_std": round(statistics.pstdev(cv["rmse"]), 4),
                "cv_max_error": max(cv["max_error"]),
                **{f"test_{k}": v for k, v in scores(y_test, model.predict(x_test)).items()},
                "fit_seconds": round(fit_seconds, 3),
            }
            mlflow.set_tags(tags)
            mlflow.log_params(split_params | params)
            mlflow.log_metrics(metrics)
            for step in range(FOLDS):
                mlflow.log_metrics({f"cv_{k}_fold": v[step] for k, v in cv.items()}, step=step)
            mlflow.log_input(dataset, context="training")
            mlflow.sklearn.log_model(
                model,
                name="model",
                input_example=x_train.head(5),
                skops_trusted_types=TRUSTED_TYPES,
            )
        runs[name] = {"run_id": run.info.run_id, "params": params, "metrics": metrics, "cv": cv}
        print(f"{name}: {metrics}")

    summary = {
        "experiment": EXPERIMENT,
        "tags": tags,
        "params": split_params,
        "runs": runs,
        "env": environment() | {"mlflow": mlflow.__version__},
    }
    ARTIFACTS.mkdir(exist_ok=True)
    (ARTIFACTS / "experiments.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"Saved {ARTIFACTS}/experiments.json")


if __name__ == "__main__":
    main()
