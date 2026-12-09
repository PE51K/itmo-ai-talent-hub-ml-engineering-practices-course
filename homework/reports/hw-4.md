# HW4: DVC reruns only the stages whose inputs changed and restores earlier runs from its run cache

DVC 3.67.1 runs the project as one pipeline of four stages in [`dvc.yaml`](../dvc.yaml): `get_data` downloads [UCI Wine Quality](../data/README.md), `prepare` joins the two files and drops repeated rows, `train` fits the model that the `train` section of [`params.yaml`](../params.yaml) describes, and `evaluate` scores that model on the test split. All runs used a fresh clone of the repository with the code of this homework, on an Apple M4 (10 cores) with macOS 27.2.1 and Python 3.14.3, on 09.12.2026; the [README](../README.md#run-the-pipeline-with-dvc) explains each command. The images show the colored output of each command, recorded through a pseudo-terminal and rendered as PNG from the final screen of a terminal emulator; `…/` stands for the folder of the clone.

## Each requirement has a file or a command

| Requirement | Where |
|---|---|
| A DVC or Snakemake pipeline | DVC: [`dvc.yaml`](../dvc.yaml) defines the stages, [`dvc.lock`](../dvc.lock) records the last run of each |
| Stages `prepare`, `train`, and `evaluate` | [`dvc.yaml`](../dvc.yaml); `get_data` of HW2 runs before `prepare` |
| Model parameters in a YAML file | [`params.yaml`](../params.yaml) with the sections `split`, `train`, and `experiments`; `src/train.py` reads it, and `dvc.yaml` lists the sections each stage depends on |
| A rerun without changes trains nothing | [Second run](#the-first-run-took-41-s-and-a-second-run-without-changes-ran-no-stage) |
| A parameter change reruns only the stages that depend on it | [`train.n_estimators`](#raising-n_estimators-from-100-to-300-reran-train-and-evaluate-and-restoring-100-took-both-from-the-run-cache); [code of `prepare`](#the-prepare-code-of-data-v1-reran-prepare-train-and-evaluate) |
| A failing stage stops the stages after it and leaves a readable log | [Failure of `train`](#a-failing-train-stage-stops-the-pipeline-before-evaluate-and-keeps-the-last-dvclock-and-metrics) |
| The graph, the first run, the run from the cache, the rerun after a parameter change | The sections below |

## The four stages pass the data, the model, and the metrics in one line

`uv run dvc dag --md` prints the graph of the stages:

```mermaid
flowchart TD
	node1["evaluate"]
	node2["get_data"]
	node3["prepare"]
	node4["train"]
	node2-->node3
	node3-->node1
	node3-->node4
	node4-->node1
```

An arrow joins two stages when an output of the first is a dependency of the second.

| Stage | Command | Dependencies | Parameters | Outputs |
|---|---|---|---|---|
| `get_data` | `python -m src.get_data` | `src/get_data.py` | None | `data/raw/`, the two CSV files of the UCI archive |
| `prepare` | `python -m src.prepare` | `src/prepare.py`, `data/raw/` | None | `data/prepared/wine.csv`, 5320 wines |
| `train` | `python -m src.train` | `src/train.py`, `data/prepared/wine.csv` | `split`, `train` | `artifacts/model.pkl`, the fitted model |
| `evaluate` | `python -m src.evaluate` | `src/evaluate.py`, `src/train.py`, `data/prepared/wine.csv`, `artifacts/model.pkl` | `split` | `artifacts/metrics.json`, the test errors of the model and of the training mean |

`train` and `evaluate` both call `split` in `src/train.py`, which holds out 20% of the wines (seed 42, the `split` section), so `evaluate` scores the model on the 1064 wines that `train` did not fit on. Git tracks `artifacts/metrics.json` (`cache: false` in `dvc.yaml`); the DVC cache holds the data and `model.pkl`.

## The first run took 41 s, and a second run without changes ran no stage

The clone started with the `dvc.lock` of HW3, which has entries for `get_data` and `prepare` only, and with no data and no model. `dvc repro` ran the four stages in the order of the graph: it downloaded 6497 wines, kept 5320, fit the random forest of 100 trees on 4256 of them, and scored it on the other 1064, with a root mean squared error (RMSE) of 0.6648 against 0.8676 for the training mean. The run took 40.7 s of wall time and 8.4 s of user CPU time; the gap includes the download of the UCI archive. A second `dvc repro` found every dependency, parameter, and output equal to `dvc.lock`, ran no stage, and took 0.53 s. The `dvc.lock` and `metrics.json` of the first run were byte-identical to the ones in the repository, which an earlier run in the working copy wrote.

![First and second dvc repro in a fresh clone](images/hw-4-repro.png)

## Raising n_estimators from 100 to 300 reran train and evaluate, and restoring 100 took both from the run cache

`dvc params diff` listed one change, `train.n_estimators` from 100 to 300. `dvc repro` skipped `get_data` and `prepare`, which depend on no parameter, and ran `train` and `evaluate`. The random forest of 300 trees had a test RMSE of 0.6632 against 0.6648 for 100 trees, a mean absolute error of 0.5095 against 0.5087, and an R² of 0.415 against 0.4122, on one split and one forest seed (42). After `git checkout params.yaml`, `dvc repro` ran neither stage: the run cache (`.dvc/cache/runs/`) had a run of each stage with the same dependencies and parameters, and DVC copied its `model.pkl` and `metrics.json` from the cache.

![Change of train.n_estimators and its revert](images/hw-4-params.png)

## The prepare code of data-v1 reran prepare, train, and evaluate

`git checkout data-v1 -- src/prepare.py` restored the version of `src/prepare.py` that keeps the 1177 repeated rows. `dvc repro` skipped `get_data`, ran `prepare`, which wrote 6497 wines, and ran `train` and `evaluate` on the new `wine.csv`, with 5197 training and 1300 test wines. The test RMSE was 0.6081; this test split is a different set of wines, and on `data-v1` a repeated wine can be in both splits, so it does not compare with the 0.6648 on `data-v2`. With `src/prepare.py` of the branch restored, `dvc repro` took the outputs of all three stages from the run cache and ran none.

![Change of the prepare code and its revert](images/hw-4-data.png)

## A failing train stage stops the pipeline before evaluate and keeps the last dvc.lock and metrics

With `train.model` set to `gradient_boosting`, a model that `build` in `src/train.py` does not construct, `src.train` raised `ValueError: model 'gradient_boosting' in params.yaml: expected random_forest or ridge` and exited with code 1. DVC printed `ERROR: failed to reproduce 'train'`, did not run `evaluate`, and exited with code 255. DVC deletes the outputs of a stage before it runs it, so `model.pkl` was gone and no later stage could read a model fit with other parameters. `dvc status` listed `train` and `evaluate` as changed, and `git status` listed `params.yaml` as the only changed file: `dvc.lock` and `metrics.json` kept the last successful run. After `git checkout params.yaml`, `dvc repro` took `model.pkl` from the run cache and skipped `evaluate`, whose dependencies matched `dvc.lock` again, and `git status` in the clone listed no changes. A parameter value that scikit-learn rejects stops the pipeline at the same place: in an earlier run of the same scenarios, `n_estimators: 0` ended `train` with `InvalidParameterError: The 'n_estimators' parameter of RandomForestRegressor must be an int in the range [1, inf). Got 0 instead.`

![Failure of the train stage and its fix](images/hw-4-failure.png)
