# Wine quality regression

The project predicts the quality score of Portuguese Vinho Verde wines from 11 physicochemical measurements and the wine color; homeworks 1-6 of the course develop it on this one dataset. The current model is ridge regression (scikit-learn `Ridge`, alpha 1.0, after `StandardScaler`); [`reports/hw-1.md`](reports/hw-1.md) compares its test errors with predicting the training mean.

| Path | Content |
|---|---|
| [`src/get_data.py`](src/get_data.py) | Downloads the dataset into `data/raw/` and checks each file by SHA-256 |
| [`src/train.py`](src/train.py) | Trains the model on `data/raw/`, writes `artifacts/model.pkl` and `artifacts/metrics.json` |
| [`pyproject.toml`](pyproject.toml), [`uv.lock`](uv.lock) | Dependencies (exact versions in `uv.lock`) and Ruff settings |
| [`.pre-commit-config.yaml`](.pre-commit-config.yaml) | Whitespace, YAML, TOML, and file size hooks; `ruff check` and `ruff format` |
| [`reports/`](reports) | Homework reports `hw-N.md` with screenshots in `reports/images/` |

Git does not track `data/` and `artifacts/model.pkl`; `src.get_data` and `src.train` recreate them.

## Dataset: UCI Wine Quality, CC BY 4.0

[Wine Quality](https://archive.ics.uci.edu/dataset/186/wine+quality) from the UCI Machine Learning Repository (DOI [10.24432/C56S3T](https://doi.org/10.24432/C56S3T)) has 1599 red and 4898 white wines in two CSV files. Each row has 11 physicochemical measurements (fixed acidity, volatile acidity, citric acid, residual sugar, chlorides, free sulfur dioxide, total sulfur dioxide, density, pH, sulphates, alcohol) and the target `quality`, the median of at least 3 expert grades on a 0-10 scale; the observed scores are 3 to 9. The license is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), and the authors ask to cite P. Cortez, A. Cerdeira, F. Almeida, T. Matos and J. Reis, "Modeling wine preferences by data mining from physicochemical properties", Decision Support Systems 47(4):547-553, 2009, [doi:10.1016/j.dss.2009.05.016](https://doi.org/10.1016/j.dss.2009.05.016). The files have 240 (red) and 937 (white) rows that repeat an earlier row of the same file; `src/train.py` keeps them.

## Install the dependencies

The project needs [uv](https://docs.astral.sh/uv/); uv installs Python 3.14 from [`.python-version`](.python-version) if it is missing. All commands run from this folder:

```sh
uv sync --locked
```

`--locked` installs the versions in `uv.lock` and fails if `pyproject.toml` no longer matches the lock file.

## Download the data

```sh
uv run python -m src.get_data
```

The script keeps `data/raw/winequality-red.csv` and `data/raw/winequality-white.csv` when their SHA-256 matches the one in `src/get_data.py`. For a missing or changed file, it downloads the UCI archive, extracts the file, and exits with an error if the extracted file's SHA-256 differs as well. UCI needs no account or token.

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

The script joins the two CSV files with an `is_red` column, holds out 20% of the rows (seed 42) for testing, fits the model on the rest, and writes `artifacts/model.pkl` (the fitted scikit-learn pipeline, loaded with `pickle.load`) and `artifacts/metrics.json`. The metrics file has the parameters, the split sizes, root mean squared error, mean absolute error, and R² on the test split for the model and for the training mean, and the Python, pandas, scikit-learn, and platform versions of the run.
