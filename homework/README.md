# Wine quality regression

The project predicts the quality score of Portuguese Vinho Verde wines from 11 physicochemical measurements and the wine color; homeworks 1-6 of the course develop it on this one dataset, [UCI Wine Quality](data/README.md) (CC BY 4.0). The current model is a random forest of 100 trees (scikit-learn `RandomForestRegressor`), which had a lower cross-validated error than ridge regression in the MLflow comparison of [HW3](reports/hw-3.md). One DVC pipeline downloads the data, prepares it, trains the model set in [`params.yaml`](params.yaml), and writes its test errors next to those of predicting the training mean into [`artifacts/metrics.json`](artifacts/metrics.json).

| Path | Content |
|---|---|
| [`src/get_data.py`](src/get_data.py) | Downloads the dataset into `data/raw/` and checks each file by SHA-256 |
| [`src/prepare.py`](src/prepare.py) | Joins the two raw files into `data/prepared/wine.csv` |
| [`src/train.py`](src/train.py) | Reads `params.yaml`, defines the split and the models, fits the model of the `train` section on the training rows of `data/prepared/wine.csv`, writes `artifacts/model.pkl` |
| [`src/evaluate.py`](src/evaluate.py) | Scores `artifacts/model.pkl` and the training mean on the test rows, writes `artifacts/metrics.json` |
| [`src/experiments.py`](src/experiments.py) | Trains every model of the `experiments` section of `params.yaml` on one split, logs each as an MLflow run, writes `artifacts/experiments.json` |
| [`src/log_run.py`](src/log_run.py) | Logs the parameters, metrics, and model of the last `dvc repro` as one MLflow run |
| [`src/register.py`](src/register.py) | Registers the model of the last `dvc repro` as a version in the GitLab model registry |
| [`tests/`](tests) | pytest checks of the prepared data, `src.prepare`, the split, and the model of the stage `train` |
| [`params.yaml`](params.yaml) | The split, the model of the stage `train`, and the models of `src.experiments` |
| [`dvc.yaml`](dvc.yaml), [`dvc.lock`](dvc.lock) | DVC stages `get_data`, `prepare`, `train`, and `evaluate`; the MD5 hashes of their dependencies and outputs and the values of their parameters |
| [`.dvc/config`](.dvc/config) | DVC remote `storage` |
| [`data/README.md`](data/README.md) | Source, license, columns, and files of the dataset |
| [`pyproject.toml`](pyproject.toml), [`uv.lock`](uv.lock) | Dependencies (exact versions in `uv.lock`), Ruff and pytest settings |
| [`.pre-commit-config.yaml`](.pre-commit-config.yaml) | Whitespace, YAML, TOML, and file size hooks; `ruff check` and `ruff format` |
| [`../.gitlab-ci.yml`](../.gitlab-ci.yml) | GitLab CI jobs `lint`, `test`, `smoke-train`, and `register-model` |
| [`reports/`](reports) | Homework reports `hw-N.md` with screenshots in `reports/images/` |
| [`seminar_zenml/`](seminar_zenml/README.md) | A seminar talk on ZenML: the split, training, and scoring of `src/` as a ZenML pipeline, a separate uv project |

Git does not track the data files, `artifacts/model.pkl`, and the MLflow store `mlflow.db` and `mlruns/`; DVC recreates the data and the model, and `src.experiments` the MLflow runs.

## Install the dependencies

The project needs [uv](https://docs.astral.sh/uv/); uv installs Python 3.14 from [`.python-version`](.python-version) if it is missing. All commands run from this folder:

```sh
uv sync --locked
```

`--locked` installs the versions in `uv.lock` and fails if `pyproject.toml` no longer matches the lock file. The dependencies include MLflow; the dev dependencies include DVC, pre-commit, and Ruff.

## Run the pipeline with DVC

```sh
uv run dvc repro          # run the stages whose dependencies or parameters changed
uv run dvc repro --force  # run every stage, also those that match dvc.lock
uv run dvc dag            # print the graph of the stages
uv run dvc status         # compare the dependencies and outputs with dvc.lock
uv run dvc params diff    # parameters changed since the last commit
uv run dvc metrics diff   # metrics changed since the last commit
uv run dvc push           # copy the outputs to the remote
uv run dvc pull           # restore missing outputs from the remote
```

`dvc repro` runs four stages in a line; each reads the output of the one before. `get_data` runs `uv run python -m src.get_data`, which downloads the UCI archive and keeps `data/raw/winequality-red.csv` and `data/raw/winequality-white.csv` when their SHA-256 matches the one in `src/get_data.py`; the script also works without DVC. `prepare` runs `uv run python -m src.prepare`, which writes `data/prepared/wine.csv`. `train` runs `uv run python -m src.train`, which fits the model of the `train` section of `params.yaml` and writes `artifacts/model.pkl`. `evaluate` runs `uv run python -m src.evaluate`, which scores the model on the test rows and writes `artifacts/metrics.json`. [Set the model in params.yaml](#set-the-model-in-paramsyaml) describes the last two.

DVC deletes the outputs of a stage before it runs, stores the new outputs in the cache `.dvc/cache/`, and writes their MD5 hashes and the values of the stage parameters into `dvc.lock`. A stage whose dependencies, parameters, and outputs match `dvc.lock` is skipped. A stage that ran before with the same dependencies and parameters is not run again either: DVC copies its outputs from the run cache `.dvc/cache/runs/`, which stays on this machine unless `dvc push --run-cache` copies it to the remote. A stage that exits with an error stops `dvc repro`: the stages after it do not run, and `dvc.lock` keeps the entries of the last successful run.

The default remote `storage` in `.dvc/config` is the local folder `/var/tmp/dvc-remote/wine-quality`, outside the clone, so another clone on the same machine pulls from it. On a new machine the remote is empty, and `dvc repro` builds the data from the UCI archive. To use another folder or a cloud bucket, override the URL in `.dvc/config.local`, which git ignores, and keep credentials there as well:

```sh
uv run dvc remote modify --local storage url /path/to/remote
```

## Switch between data versions

The git tags `data-v1` and `data-v2` mark two versions of `data/prepared/wine.csv`; [`data/README.md`](data/README.md#version-data-v2-drops-the-1177-repeated-rows-that-data-v1-keeps) lists how they differ. `git checkout` switches `dvc.yaml`, `dvc.lock`, and the code, and `dvc checkout` replaces the files in `data/` with the ones that `dvc.lock` lists:

```sh
git checkout data-v1
uv run dvc checkout   # from the cache; `uv run dvc pull` if the cache lacks the files
git checkout -        # back to the branch
uv run dvc checkout
```

Without the cache and the remote, `uv run dvc repro` at a tag rebuilds that tag's version from the UCI archive.

## Check the code

```sh
uv run pre-commit install         # once: run the hooks on every git commit
uv run pre-commit run --all-files
uv run ruff check .               # Ruff alone, without the other hooks
uv run ruff format --check .
uv run dvc repro prepare          # the tests read data/prepared/wine.csv
uv run pytest
```

The hooks trim trailing whitespace, fix missing final newlines, parse YAML and TOML files, reject files over 500 KB, and run `ruff check` and `ruff format` with the rules in `pyproject.toml`. Ruff is a dev dependency, so the hooks and `uv run ruff` use the one version in `uv.lock`. The line `files: ^homework/` in the config limits them to this folder, because pre-commit runs from the repository root. `pre-commit run --all-files` checks only files tracked by git, so a new file needs `git add` first.

The tests in [`tests/`](tests) check the data and the training. [`test_data.py`](tests/test_data.py) checks that `data/prepared/wine.csv` has the columns of the raw files and `is_red`, no missing value, no repeated row, and quality scores from 0 to 10, and runs `src.prepare` on two small files: it must mark the color and drop a repeated row of one file but keep a white wine with the measurements of a red one. [`test_train.py`](tests/test_train.py) checks that the split is the same on every call and holds out 20% of the rows, that the model of the `train` section has a lower test RMSE than the training mean, and that an unknown model name stops training. With the `src/prepare.py` of `data-v1`, which keeps the repeated rows, both data tests fail.

## Set the model in params.yaml

[`params.yaml`](params.yaml) has three sections. `split` holds `test_size` and `seed`, which `src/train.py` uses to hold out the test rows for `train`, `evaluate`, and `src.experiments`. `train` describes the model of the stage `train`, and `experiments` the models that `src.experiments` compares. In a model, `model` picks `random_forest` (`RandomForestRegressor` with `random_state` set to the split seed and `n_jobs=-1`) or `ridge` (`PolynomialFeatures` of degree `degree`, `StandardScaler`, and `Ridge`); the other keys go to `RandomForestRegressor` or `Ridge` as keyword arguments, and another value of `model` stops `src.train` with an error. The stage `train` depends on `split` and `train`, `evaluate` on `split`, so a change in `experiments` reruns neither:

```sh
uv run dvc repro                  # after editing params.yaml
uv run python -m src.train        # the same steps without DVC
uv run python -m src.evaluate
```

`artifacts/model.pkl` is the fitted scikit-learn model, loaded with `pickle.load`. `artifacts/metrics.json` has the split sizes, root mean squared error, mean absolute error, and R² on the test rows for the model and for the training mean, and the Python, pandas, scikit-learn, and platform versions of the run.

## Compare models in MLflow

```sh
uv run python -m src.experiments   # train and log the three runs
uv run mlflow ui --port 8080       # open http://127.0.0.1:8080
```

`src.experiments` trains each model of the `experiments` section of `params.yaml` on the split of `src.train` and logs it as one run of the MLflow experiment `wine-quality`: `baseline` (the ridge regression of HW1), `ridge-degree-2` (the same ridge regression on the features, their squares, and their pairwise products), and `random-forest`. Each run computes 5-fold cross-validation on the training rows (folds with seed 42, the same for every run) and then fits the model on all training rows. It logs:

| Kind | Content |
|---|---|
| Parameters | The split (`test_size`, `seed`, `n_train`, `n_test`, `cv_folds`) and the model parameters from `params.yaml` |
| Metrics | `cv_rmse_mean` and `cv_rmse_std` over the folds, `cv_max_error` (the largest absolute error on any fold); `cv_rmse_fold` and `cv_max_error_fold` with the fold as the step; `test_rmse`, `test_mae`, `test_r2`; `fit_seconds` of the final fit |
| Tags | `data_version` (the `data-v*` tag whose `dvc.lock` lists the MD5 of `data/prepared/wine.csv`, or `untagged`), `data_md5`, `git_commit`, and `git_dirty` (`true` if `git status` lists changes in this folder) |
| Dataset | `data/prepared/wine.csv` as the training input, named after `data_version` |
| Model | The fitted model in the MLflow sklearn format, serialized with skops, with an input example of 5 training rows |

Every call adds three new runs. Without `MLFLOW_TRACKING_URI`, MLflow writes the runs into `mlflow.db` and the models into `mlruns/` in this folder, and `mlflow ui` reads the same `mlflow.db`; with the variable set, the runs go to that server. The UI runs on port 8080 because on macOS the AirPlay receiver of ControlCenter listens on port 5000, the MLflow default. The script also writes the parameters, the metrics, the per-fold errors, and the run IDs of all three runs into `artifacts/experiments.json`, which git tracks.

## Check, test, and train in GitLab CI

[`.gitlab-ci.yml`](../.gitlab-ci.yml) at the repository root runs the commands of this README on every push to the GitLab copy of the repository, which is a project of GitLab CE 19.6.4 running in Docker on the Mac: [the last pipeline on `main`](http://gitlab.localhost:8929/root/itmo-ai-talent-hub-ml-engineering-practices-course/-/pipelines/main/latest), [Model experiments](http://gitlab.localhost:8929/root/itmo-ai-talent-hub-ml-engineering-practices-course/-/ml/experiments), and [the model registry](http://gitlab.localhost:8929/root/itmo-ai-talent-hub-ml-engineering-practices-course/-/ml/models). [`reports/hw-5.md`](reports/hw-5.md) describes that instance and shows these pages. Each job runs in the image `ghcr.io/astral-sh/uv:0.10.7-python3.14-trixie`, which has uv 0.10.7 and Python 3.14.3, and starts with `uv sync --locked` in this folder, so CI uses the package versions of `uv.lock`. The GitLab cache keeps the downloaded wheels in `.uv-cache/` and the pre-commit hooks in `.pre-commit-cache/` for the next jobs, until `uv.lock` or `.pre-commit-config.yaml` changes:

| Job | Commands | Starts when |
|---|---|---|
| `lint` | `uv run pre-commit run --all-files` | At once |
| `test` | `uv run dvc repro prepare`, `uv run pytest` | At once |
| `smoke-train` | `uv run dvc repro --force`, `uv run python -m src.log_run` | `lint` and `test` passed |
| `register-model` | `uv run python -m src.register 0.1.0` | `smoke-train` passed, on `main` only |

A fresh clone has `artifacts/metrics.json` but no data and no model, and `dvc repro` would rebuild the data and the model but skip `evaluate`, whose inputs then match `dvc.lock` again; `--force` makes `smoke-train` score the model it trained. A command that exits with an error fails its job and the pipeline, and GitLab does not start the jobs that need the failed one, so no model is trained or registered after a lint or test error. `smoke-train` keeps `artifacts/metrics.json`, `artifacts/model.pkl`, and `data/prepared/wine.csv` as job artifacts, and `register-model` reads them.

The CI jobs log to the MLflow-compatible API of GitLab, which reads two CI/CD variables of the project: `MLFLOW_TRACKING_URI`, set to `<GitLab URL>/api/v4/projects/<project ID>/ml/mlflow`, and `MLFLOW_TRACKING_TOKEN`, a masked access token with the `api` scope that git does not store. `src.log_run` logs the last `dvc repro` as one run of the experiment `wine-quality` in Model experiments:

| Kind | Content |
|---|---|
| Parameters | The split (`test_size`, `seed`, `n_train`, `n_test`) and the `train` section of `params.yaml` |
| Metrics | `test_rmse`, `test_mae`, `test_r2` of the model and `train_mean_test_*` of the training mean, from `artifacts/metrics.json` |
| Tags | `data_version`, `data_md5`, `git_commit`; in CI `gitlab.CI_JOB_ID`, by which GitLab links the run to its job, `ci_job_url`, and `ci_pipeline_url` |
| Artifacts | The files that `mlflow.sklearn.save_model` writes for `artifacts/model.pkl` (`MLmodel`, `model.skops`, the environment, the input example), `metrics.json`, and `dataset.json` with the source, license, data version, MD5, rows, features, and target |

GitLab stores run artifacts without folders and does not support the logged models of MLflow 3 ([MLflow client compatibility](https://docs.gitlab.com/user/project/ml/experiment_tracking/mlflow_client/)), so `src.log_run` saves the model with `save_model` and uploads its files one by one instead of calling `log_model`. After the upload it downloads the files through `runs:/RUN_ID/`, loads the model, and fails if its predictions on the test rows differ from those of `artifacts/model.pkl`. `src.register VERSION` creates the model `wine-quality-regressor` in the model registry if it is missing and its version `VERSION` with the same parameters, metrics, tags, and files and a description of the dataset; a version that exists is kept. GitLab has no `search_registered_models`, so `src.register` looks the model up with `get_registered_model`, and the run of a model version has an HTTP artifact URI that MLflow cannot list, so the check downloads the version through `models:/wine-quality-regressor/VERSION`. The same commands run locally with both variables exported:

```sh
export MLFLOW_TRACKING_URI=<GitLab URL>/api/v4/projects/<project ID>/ml/mlflow
export MLFLOW_TRACKING_TOKEN=...          # an access token with the api scope
uv run dvc repro
uv run python -m src.log_run
uv run python -m src.register 0.1.0
```

Without `MLFLOW_TRACKING_URI`, `src.log_run` writes the run into `mlflow.db` and `mlruns/` like `src.experiments`, and `src.register` stops, because only GitLab sets a version from the tag `gitlab.version`.
