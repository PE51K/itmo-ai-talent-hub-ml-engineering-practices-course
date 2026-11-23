# HW1: three commands install the project, download the data, and train the model

On a folder without `.venv/`, `data/`, and `artifacts/`, `uv sync --locked`, `uv run python -m src.get_data`, and `uv run python -m src.train` install 22 locked packages, download the 6497 wines of [UCI Wine Quality](https://archive.ics.uci.edu/dataset/186/wine+quality) (CC BY 4.0), and train ridge regression of the quality score. The run used macOS 27.2.1 on Apple silicon, Python 3.14.3, pandas 3.1.1, and scikit-learn 1.9.1; the [README](../README.md) explains each command.

## Each requirement has a file or a command

| Requirement | Where |
|---|---|
| Code in `src/`, raw data in `data/raw/` | [`src/get_data.py`](../src/get_data.py), [`src/train.py`](../src/train.py); git ignores `data/` |
| `pyproject.toml`, `uv.lock`, Ruff settings, pre-commit config | [`pyproject.toml`](../pyproject.toml) with `[tool.ruff]`, [`uv.lock`](../uv.lock), [`.pre-commit-config.yaml`](../.pre-commit-config.yaml) |
| `uv run python -m src.get_data` downloads the data | The script downloads the UCI archive and checks both CSV files by SHA-256; UCI needs no token |
| Source and license in the README | [README, "Dataset"](../README.md#dataset-uci-wine-quality-cc-by-40) |
| `uv run python -m src.train` writes `artifacts/model.pkl` and `artifacts/metrics.json` | [`artifacts/metrics.json`](../artifacts/metrics.json) is tracked; git ignores `model.pkl` |
| README with install, data loading, code checks, training | [README](../README.md), one section per step |

## Ridge regression lowers the test RMSE from 0.860 to 0.736

The model is `StandardScaler` followed by `Ridge(alpha=1.0)` on the 11 physicochemical measurements and an `is_red` column. It was fit on 5197 wines and evaluated on 1300 held-out wines, one random split with seed 42. The comparison is the mean quality of the training wines, predicted for every test wine. Root mean squared error (RMSE) and mean absolute error are in quality points; R² is the share of the test variance of `quality` that the predictions explain. The numbers come from [`artifacts/metrics.json` at the tag `hw-1`](https://github.com/PE51K/itmo-ai-talent-hub-ml-engineering-practices-course/blob/hw-1/homework/artifacts/metrics.json).

| Test metric | Ridge | Training mean |
|---|---|---|
| RMSE | 0.7357 | 0.8596 |
| Mean absolute error | 0.5644 | 0.6691 |
| R² | 0.2672 | -0.0005 |

The raw files have 1177 rows that repeat an earlier row, and the split keeps them, so some test wines also appear in the training split.

## A run from a clean folder passes every step

The images show the colored output of each command, recorded through a pseudo-terminal on 23.11.2026 and rendered as PNG. `uv sync --locked` created `.venv/` from `uv.lock`, and `src.get_data` downloaded both files and matched their SHA-256:

![uv sync and data download](images/hw-1-get-data.png)

A file `src/violations.py` with an unused import, a comparison to `None` by `==`, a trailing space, and a double space failed 3 hooks: `trailing-whitespace` and `ruff-format` rewrote the file, and `ruff check` reported F401 and E711. The file was deleted after the run.

![pre-commit failing on src/violations.py](images/hw-1-pre-commit-fail.png)

On the project files, all 7 hooks passed:

![pre-commit passing on all files](images/hw-1-pre-commit-pass.png)

`src.train` wrote the model and the metrics file:

![training and metrics.json](images/hw-1-train.png)
