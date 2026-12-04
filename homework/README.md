# Wine quality regression

The project predicts the quality score of Portuguese Vinho Verde wines from 11 physicochemical measurements and the wine color; homeworks 1-6 of the course develop it on this one dataset, [UCI Wine Quality](data/README.md) (CC BY 4.0). The current model is a random forest of 100 trees (scikit-learn `RandomForestRegressor`), which had a lower cross-validated error than ridge regression in the MLflow comparison of [HW3](reports/hw-3.md); [`artifacts/metrics.json`](artifacts/metrics.json) has its test errors next to those of predicting the training mean.

| Path | Content |
|---|---|
| [`src/get_data.py`](src/get_data.py) | Downloads the dataset into `data/raw/` and checks each file by SHA-256 |
| [`src/prepare.py`](src/prepare.py) | Joins the two raw files into `data/prepared/wine.csv` |
| [`src/train.py`](src/train.py) | Defines the compared models and the split, trains the chosen model on `data/prepared/wine.csv`, writes `artifacts/model.pkl` and `artifacts/metrics.json` |
| [`src/experiments.py`](src/experiments.py) | Trains every model of `src/train.py` on one split, logs each as an MLflow run, writes `artifacts/experiments.json` |
| [`dvc.yaml`](dvc.yaml), [`dvc.lock`](dvc.lock) | DVC stages `get_data` and `prepare`, and the MD5 hashes of their dependencies and outputs |
| [`.dvc/config`](.dvc/config) | DVC remote `storage` |
| [`data/README.md`](data/README.md) | Source, license, columns, and files of the dataset |
| [`pyproject.toml`](pyproject.toml), [`uv.lock`](uv.lock) | Dependencies (exact versions in `uv.lock`) and Ruff settings |
| [`.pre-commit-config.yaml`](.pre-commit-config.yaml) | Whitespace, YAML, TOML, and file size hooks; `ruff check` and `ruff format` |
| [`reports/`](reports) | Homework reports `hw-N.md` with screenshots in `reports/images/` |

Git does not track the data files, `artifacts/model.pkl`, and the MLflow store `mlflow.db` and `mlruns/`; DVC recreates the data, `src.train` the model, and `src.experiments` the MLflow runs.

## Install the dependencies

The project needs [uv](https://docs.astral.sh/uv/); uv installs Python 3.14 from [`.python-version`](.python-version) if it is missing. All commands run from this folder:

```sh
uv sync --locked
```

`--locked` installs the versions in `uv.lock` and fails if `pyproject.toml` no longer matches the lock file. The dependencies include MLflow; the dev dependencies include DVC, pre-commit, and Ruff.

## Build the data with DVC

```sh
uv run dvc repro   # run the stages whose dependencies changed
uv run dvc push    # copy the outputs to the remote
uv run dvc pull    # restore missing outputs from the remote
uv run dvc status  # compare the outputs with dvc.lock
```

`dvc repro` runs two stages. `get_data` runs `uv run python -m src.get_data`, which downloads the UCI archive and keeps `data/raw/winequality-red.csv` and `data/raw/winequality-white.csv` when their SHA-256 matches the one in `src/get_data.py`; the script also works without DVC. `prepare` runs `uv run python -m src.prepare`, which writes `data/prepared/wine.csv`. DVC deletes the outputs of a stage before it runs, stores the new outputs in the cache `.dvc/cache/`, and writes their MD5 hashes into `dvc.lock`; a stage whose dependencies and outputs match `dvc.lock` is skipped. `uv run dvc dag` prints the order of the stages.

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
```

The hooks trim trailing whitespace, fix missing final newlines, parse YAML and TOML files, reject files over 500 KB, and run `ruff check` and `ruff format` with the rules in `pyproject.toml`. Ruff is a dev dependency, so the hooks and `uv run ruff` use the one version in `uv.lock`. The line `files: ^homework/` in the config limits them to this folder, because pre-commit runs from the repository root. `pre-commit run --all-files` checks only files tracked by git, so a new file needs `git add` first.

## Train the model

```sh
uv run python -m src.train
```

The script reads `data/prepared/wine.csv`, holds out 20% of the rows (seed 42) for testing, fits the model `CHOSEN` of `MODELS` on the rest, and writes `artifacts/model.pkl` (the fitted scikit-learn model, loaded with `pickle.load`) and `artifacts/metrics.json`. The metrics file has the parameters, the split sizes, root mean squared error, mean absolute error, and R² on the test split for the model and for the training mean, and the Python, pandas, scikit-learn, and platform versions of the run.

## Compare models in MLflow

```sh
uv run python -m src.experiments   # train and log the three runs
uv run mlflow ui --port 8080       # open http://127.0.0.1:8080
```

`src.experiments` trains each model of `MODELS` in `src/train.py` on the split of `src.train` and logs it as one run of the MLflow experiment `wine-quality`: `baseline` (the ridge regression of HW1), `ridge-degree-2` (the same ridge regression on the features, their squares, and their pairwise products), and `random-forest`. Each run computes 5-fold cross-validation on the training rows (folds with seed 42, the same for every run) and then fits the model on all training rows. It logs:

| Kind | Content |
|---|---|
| Parameters | The split (`test_size`, `seed`, `n_train`, `n_test`, `cv_folds`) and the model parameters from `MODELS` |
| Metrics | `cv_rmse_mean` and `cv_rmse_std` over the folds, `cv_max_error` (the largest absolute error on any fold); `cv_rmse_fold` and `cv_max_error_fold` with the fold as the step; `test_rmse`, `test_mae`, `test_r2`; `fit_seconds` of the final fit |
| Tags | `data_version` (the `data-v*` tag whose `dvc.lock` lists the MD5 of `data/prepared/wine.csv`, or `untagged`), `data_md5`, `git_commit`, and `git_dirty` (`true` if `git status` lists changes in this folder) |
| Dataset | `data/prepared/wine.csv` as the training input, named after `data_version` |
| Model | The fitted model in the MLflow sklearn format, serialized with skops, with an input example of 5 training rows |

Every call adds three new runs. Without `MLFLOW_TRACKING_URI`, MLflow writes the runs into `mlflow.db` and the models into `mlruns/` in this folder, and `mlflow ui` reads the same `mlflow.db`; with the variable set, the runs go to that server. The UI runs on port 8080 because on macOS the AirPlay receiver of ControlCenter listens on port 5000, the MLflow default. The script also writes the parameters, the metrics, the per-fold errors, and the run IDs of all three runs into `artifacts/experiments.json`, which git tracks.
