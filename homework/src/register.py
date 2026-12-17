"""Register the model of the last `dvc repro` as a version in the GitLab model registry."""

import argparse

import mlflow
from mlflow import MlflowClient
from mlflow.exceptions import MlflowException

from src.log_run import log, record

MODEL_NAME = "wine-quality-regressor"


def describe(rec):
    p, m, d, t = rec["params"], rec["metrics"], rec["dataset"], rec["tags"]
    model = ", ".join(f"{k}={v}" for k, v in p.items() if k not in ("test_size", "seed"))
    return (
        f"The `train` model of params.yaml ({model}), chosen in reports/hw-3.md. "
        f"Data: {d['name']} {d['version']} ({d['source']}, {d['license']}), "
        f"{d['rows']} Vinho Verde wines ({d['red']} red, {d['rows'] - d['red']} white) "
        f"with {len(d['features'])} features ({', '.join(d['features'])}) and the target "
        f"`{d['target']}`; {d['file']} with MD5 {d['md5']}; split seed {p['seed']}. "
        f"Test RMSE {m['test_rmse']}, MAE {m['test_mae']}, R² {m['test_r2']} on {p['n_test']} "
        f"wines; the training mean has RMSE {m['train_mean_test_rmse']}. "
        f"Commit {t['git_commit']}, CI job {t.get('ci_job_url', 'none')}."
    )


def missing(get, *args):
    try:
        get(*args)
    except MlflowException as e:
        if e.error_code != "RESOURCE_DOES_NOT_EXIST":
            raise
        return True
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", help="semantic version, such as 0.1.0")
    version = parser.parse_args().version
    # GitLab reads the version from the tag gitlab.version; MLflow servers number them 1, 2, ...
    if "/ml/mlflow" not in mlflow.get_tracking_uri():
        raise SystemExit("Set MLFLOW_TRACKING_URI to <gitlab>/api/v4/projects/<id>/ml/mlflow")
    client = MlflowClient()
    if not missing(client.get_model_version, MODEL_NAME, version):
        print(f"{MODEL_NAME} {version} exists and is kept; register a new model as a new version")
        return
    # GitLab supports get_registered_model, not search_registered_models.
    if missing(client.get_registered_model, MODEL_NAME):
        client.create_registered_model(
            MODEL_NAME, description="Regression of the quality score of UCI Wine Quality wines"
        )
    rec = record()
    model_version = client.create_model_version(
        MODEL_NAME, source="", tags={"gitlab.version": version}, description=describe(rec)
    )
    # The run of a model version has an artifact URI that MLflow cannot list; models:/ resolves it.
    log(model_version.run_id, rec, f"models:/{MODEL_NAME}/{version}")
    print(f"Registered {MODEL_NAME} {model_version.version}: {describe(rec)}")


if __name__ == "__main__":
    main()
