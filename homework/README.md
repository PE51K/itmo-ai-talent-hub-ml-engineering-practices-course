# Wine quality regression

The project predicts the quality score of Portuguese Vinho Verde wines from 11 physicochemical measurements and the wine color; homeworks 1-6 of the course develop it on this one dataset, [UCI Wine Quality](data/README.md) (CC BY 4.0). The current model is ridge regression (scikit-learn `Ridge`, alpha 1.0, after `StandardScaler`); [`artifacts/metrics.json`](artifacts/metrics.json) has its test errors next to those of predicting the training mean.

| Path | Content |
|---|---|
| [`src/get_data.py`](src/get_data.py) | Downloads the dataset into `data/raw/` and checks each file by SHA-256 |
| [`src/prepare.py`](src/prepare.py) | Joins the two raw files into `data/prepared/wine.csv` |
| [`src/train.py`](src/train.py) | Trains the model on `data/prepared/wine.csv`, writes `artifacts/model.pkl` and `artifacts/metrics.json` |
| [`dvc.yaml`](dvc.yaml), [`dvc.lock`](dvc.lock) | DVC stages `get_data` and `prepare`, and the MD5 hashes of their dependencies and outputs |
| [`.dvc/config`](.dvc/config) | DVC remote `storage` |
| [`data/README.md`](data/README.md) | Source, license, columns, and files of the dataset |
| [`pyproject.toml`](pyproject.toml), [`uv.lock`](uv.lock) | Dependencies (exact versions in `uv.lock`) and Ruff settings |
| [`.pre-commit-config.yaml`](.pre-commit-config.yaml) | Whitespace, YAML, TOML, and file size hooks; `ruff check` and `ruff format` |
| [`reports/`](reports) | Homework reports `hw-N.md` with screenshots in `reports/images/` |

Git does not track the data files and `artifacts/model.pkl`; DVC recreates the data, and `src.train` the model.

## Install the dependencies

The project needs [uv](https://docs.astral.sh/uv/); uv installs Python 3.14 from [`.python-version`](.python-version) if it is missing. All commands run from this folder:

```sh
uv sync --locked
```

`--locked` installs the versions in `uv.lock` and fails if `pyproject.toml` no longer matches the lock file. The dev dependencies include DVC, pre-commit, and Ruff.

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

The script reads `data/prepared/wine.csv`, holds out 20% of the rows (seed 42) for testing, fits the model on the rest, and writes `artifacts/model.pkl` (the fitted scikit-learn pipeline, loaded with `pickle.load`) and `artifacts/metrics.json`. The metrics file has the parameters, the split sizes, root mean squared error, mean absolute error, and R² on the test split for the model and for the training mean, and the Python, pandas, scikit-learn, and platform versions of the run.
