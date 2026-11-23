# HW2: DVC builds the wine dataset from scratch and restores two tagged versions

DVC 3.67.1 runs two stages: `get_data` downloads the 6497 wines of [UCI Wine Quality](../data/README.md) into `data/raw/`, and `prepare` joins the two files into `data/prepared/wine.csv`. The git tag `data-v1` keeps the 1177 repeated rows of the raw files (6497 rows), and `data-v2` drops them (5320 rows). The default DVC remote is a local folder outside the clone. The runs used macOS 27.2.1 on Apple silicon and Python 3.14.3; the [README](../README.md#build-the-data-with-dvc) explains each command, and [`data/README.md`](../data/README.md) describes the source, the columns, and both versions. The images show the colored output of each command, recorded through a pseudo-terminal on 23.11.2026 and rendered as PNG from the final screen of a terminal emulator.

## Each requirement has a file or a command

| Requirement | Where |
|---|---|
| Stage `get_data` downloads the dataset and saves the raw data as a DVC output | [`dvc.yaml`](../dvc.yaml): `get_data` runs `src.get_data`, output `data/raw` |
| A DVC remote, local or cloud | [`.dvc/config`](../.dvc/config): default remote `storage`, the folder `/var/tmp/dvc-remote/wine-quality` |
| Two data versions with the git tags `data-v1` and `data-v2` | The tags; [`data/README.md`](../data/README.md#version-data-v2-drops-the-1177-repeated-rows-that-data-v1-keeps) compares the versions |
| A data preparation stage in `dvc.yaml` | `prepare` runs `src.prepare`, from `data/raw` to `data/prepared/wine.csv` |
| `data/README.md` with the source, the features, and the target | [`data/README.md`](../data/README.md) |
| The DAG, the remote without secrets, the status, the restore of both versions | [DAG, remote, and status](#the-pipeline-matches-dvclock-and-the-remote-config-holds-only-a-path); [restore of both versions](#data-v1-and-data-v2-restore-6497-and-5320-rows) |

## The pipeline matches dvc.lock, and the remote config holds only a path

`dvc dag` shows that `prepare` runs after `get_data`, because it depends on `data/raw`. `.dvc/config` has the remote name and its folder and no credentials; `dvc remote modify --local` writes credentials into `.dvc/config.local`, which git ignores. `dvc status` found the outputs in the working copy equal to the hashes in `dvc.lock`. The two commits that changed `dvc.lock` carry the two tags, and `dvc diff data-v1 data-v2` lists `data/prepared/wine.csv` as the one modified output.

![DVC DAG, remote, status, and diff between the tags](images/hw-2-dvc-state.png)

## One command builds both datasets in a fresh clone

A fresh clone of the branch had no data files in `data/`, only `data/README.md` and the `.gitignore` files. `dvc repro` downloaded the archive, matched the SHA-256 of both raw files, and wrote `data/prepared/wine.csv` with 5320 rows; `dvc status` then found nothing to rerun.

![dvc repro in a fresh clone](images/hw-2-repro.png)

## dvc pull restores the missing data from the remote

A second fresh clone had no data and an empty cache. The remote held 5 files: the two raw CSV files, the file list of `data/raw` (`.dir`), and `wine.csv` of `data-v1` (MD5 `861bfc...`) and of `data-v2` (MD5 `eaad72...`). `dvc pull` fetched the 4 files that `dvc.lock` of `data-v2` lists and wrote `data/raw/` and `data/prepared/wine.csv`, which `dvc status` found equal to `dvc.lock`.

![dvc pull in a fresh clone](images/hw-2-pull.png)

## data-v1 and data-v2 restore 6497 and 5320 rows

In the same clone, `git checkout data-v1` switched `dvc.lock`, and `dvc pull` fetched one file, `wine.csv` of `data-v1`, because the cache already had the raw files. The file had 6497 rows and the MD5 `861bfc2543c54dbfe2d2491e6cf4d3c9` from `dvc.lock` at `data-v1`. `git checkout data-v2` and `dvc checkout` restored `wine.csv` of `data-v2` from the cache, without the remote: 5320 rows, MD5 `eaad720e2e58598b17903e87a60df7bc`.

![Restore of data-v1 and data-v2](images/hw-2-versions.png)
