# Wine quality data

The DVC pipeline in [`dvc.yaml`](../dvc.yaml) writes two outputs into this folder: `raw/` with the two CSV files of the UCI archive, and `prepared/wine.csv`, the table that `src/train.py` reads. Git tracks this README and the `.gitignore` files that DVC writes; [`dvc.lock`](../dvc.lock) records the MD5 hash of each output, and the DVC cache and remote hold the files. The [homework README](../README.md#build-the-data-with-dvc) has the commands.

## Source: UCI Wine Quality, CC BY 4.0

[Wine Quality](https://archive.ics.uci.edu/dataset/186/wine+quality) from the UCI Machine Learning Repository (DOI [10.24432/C56S3T](https://doi.org/10.24432/C56S3T)) has 1599 red and 4898 white wines of the Portuguese Vinho Verde variety. The license is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), and the authors ask to cite P. Cortez, A. Cerdeira, F. Almeida, T. Matos and J. Reis, "Modeling wine preferences by data mining from physicochemical properties", Decision Support Systems 47(4):547-553, 2009, [doi:10.1016/j.dss.2009.05.016](https://doi.org/10.1016/j.dss.2009.05.016). The stage `get_data` downloads the archive [`wine+quality.zip`](https://archive.ics.uci.edu/static/public/186/wine+quality.zip), extracts the two CSV files, and checks them against the SHA-256 in [`src/get_data.py`](../src/get_data.py); UCI needs no account or token.

## Features and target

Each wine has 11 physicochemical measurements, the features, and the target `quality`: according to `winequality.names` in the archive, the median of at least 3 expert grades on a scale from 0 (very bad) to 10 (very excellent). The observed scores are integers from 3 to 9, and no value is missing. The UCI page and `winequality.names` give no units for the measurements. The stage `prepare` adds the feature `is_red`:

| Column | Type | Role |
|---|---|---|
| `fixed acidity`, `volatile acidity`, `citric acid`, `residual sugar`, `chlorides`, `free sulfur dioxide`, `total sulfur dioxide`, `density`, `pH`, `sulphates`, `alcohol` | float | Features, physicochemical measurements |
| `quality` | int | Target, expert score |
| `is_red` | int | Feature, 1 for a red wine and 0 for a white wine |

## Files

| Path | DVC stage | Format | Rows |
|---|---|---|---|
| `raw/winequality-red.csv` | `get_data` | Semicolon-separated, header, 12 columns | 1599 |
| `raw/winequality-white.csv` | `get_data` | Semicolon-separated, header, 12 columns | 4898 |
| `prepared/wine.csv` | `prepare` | Comma-separated, header, 13 columns in the order of the table above | 6497 |

`prepared/wine.csv` has the red wines first, then the white ones, in the order of the raw files. The raw files have 240 (red) and 937 (white) rows that repeat an earlier row of the same file, and `prepared/wine.csv` keeps them.
