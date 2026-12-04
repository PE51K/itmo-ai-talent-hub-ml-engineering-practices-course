# HW3: a random forest lowers the cross-validated RMSE of the ridge baseline from 0.735 to 0.701

One call of `uv run python -m src.experiments` trained the ridge regression of HW1 and two changes of it on the `data-v2` version of [UCI Wine Quality](../data/README.md) (5320 wines) and logged each model as a run of the local MLflow experiment `wine-quality`. The call took 42 s on an Apple M4 (10 cores) with macOS 27.2.1, Python 3.14.3, scikit-learn 1.9.1, and MLflow 3.18.0, in a fresh clone of commit `fff0b2e`, the commit that added the script. The numbers come from [`artifacts/experiments.json`](../artifacts/experiments.json), which the script wrote; the [README](../README.md#compare-models-in-mlflow) lists what each run logs. The images are screenshots of the MLflow UI (`mlflow ui --port 8080`) in headless Chrome, taken by a Playwright script on 04.12.2026.

## Each requirement has a file or a screenshot

| Requirement | Where |
|---|---|
| One script runs a baseline and two changes | [`src/experiments.py`](../src/experiments.py) logs one run per entry of `MODELS` in [`src/train.py`](../src/train.py) |
| Parameters, metrics, and the model of each run | [Runs table](#one-call-logged-three-runs-with-the-same-data-version-and-commit) and [run page](#the-random-forest-run-has-7-parameters-9-metrics-4-tags-and-one-model) |
| Data version and git commit in the tags | Tags `data_version`, `data_md5`, `git_commit`, `git_dirty` |
| Screenshots: runs table, parameters and metrics of the chosen run, model in the artifacts, comparison | The four sections below |
| The chosen variant and the reason | [Last section](#the-random-forest-is-the-chosen-model) |

## The three runs differ only in the model parameters

All three runs use the split of `src.train`: 20% of the wines (seed 42) for testing, 4256 training and 1064 test wines. On the training wines, each run computes 5-fold cross-validation (CV) with the same folds (shuffled with seed 42), then fits the model on all training wines and scores it on the test wines. Root mean squared error (RMSE), mean absolute error, and the largest absolute error are in quality points.

| Run | Model | Change against the baseline |
|---|---|---|
| `baseline` | `StandardScaler`, then `Ridge(alpha=1.0)` on the 12 features | None: the model of HW1 and HW2 |
| `ridge-degree-2` | `PolynomialFeatures(2)`, `StandardScaler`, `Ridge(alpha=1.0)` | `degree` 1 to 2: the 12 features, their 12 squares, and their 66 pairwise products, 90 inputs |
| `random-forest` | `RandomForestRegressor(n_estimators=100, random_state=42)`, other parameters at the scikit-learn defaults | A nonlinear model in place of ridge regression |

`ridge-degree-2` tests whether products of two measurements lower the error of the linear model, and `random-forest` whether 100 trees, each of which splits the features into ranges, lower it.

## One call logged three runs with the same data version and commit

The runs table shows the three runs with their dataset (`data-v2`, MLflow digest `d0a82f90`), the logged model of each run, and selected metrics, parameters, and tags. The tag `data_version` is the `data-v*` git tag whose `dvc.lock` lists the MD5 of `data/prepared/wine.csv`, and `git_commit` is `fff0b2e` in all three runs.

![MLflow runs table of the experiment wine-quality](images/hw-3-runs.png)

## The random-forest run has 7 parameters, 9 metrics, 4 tags, and one model

The run page of the chosen run lists the split parameters and `model` and `n_estimators`, the CV and test metrics, and the tags: `data_version` `data-v2`, `data_md5` `eaad720e...` (the MD5 in `dvc.lock` at `data-v2`), `git_commit` `fff0b2e...`, and `git_dirty` `false`. MLflow also recorded the source `experiments.py` with the branch `hw3` and the commit. The metrics `cv_rmse_fold` and `cv_max_error_fold` have one value per fold, with the fold index as the step; the table shows the value of the last fold.

![Parameters, metrics, and tags of the random-forest run](images/hw-3-run.png)

## The model is an MLflow sklearn package of 14.7 MB

MLflow 3 stores the model as a logged model linked to the run, and the Artifacts tab of the run lists its files: `MLmodel`, the model `model.skops`, the environment files `conda.yaml`, `python_env.yaml`, and `requirements.txt`, and an input example of 5 training rows. `MLmodel` names the run ID, scikit-learn 1.9.1, the skops format with the tree type trusted for loading, and a size of 14735198 bytes. The two ridge models are 33676 and 36172 bytes.

![Files of the logged random-forest model](images/hw-3-model.png)

## The random forest has the lowest RMSE on every fold

The comparison page shows that the runs share `seed`, `test_size`, `n_train`, `n_test`, and `cv_folds` and differ in `alpha`, `degree`, `model`, and `n_estimators` (highlighted), with the metrics and tags of each run below.

![Comparison of the three runs](images/hw-3-compare.png)

The table comes from `artifacts/experiments.json`; the fold numbers are the MLflow steps.

| Metric | `baseline` | `ridge-degree-2` | `random-forest` |
|---|---|---|---|
| CV RMSE, fold 0 | 0.7512 | 0.7448 | 0.7210 |
| CV RMSE, fold 1 | 0.7634 | 0.8571 | 0.7168 |
| CV RMSE, fold 2 | 0.7146 | 0.7056 | 0.6939 |
| CV RMSE, fold 3 | 0.7044 | 0.6945 | 0.6789 |
| CV RMSE, fold 4 | 0.7416 | 0.7148 | 0.6931 |
| CV RMSE, mean ± std over 5 folds | 0.7350 ± 0.0222 | 0.7434 ± 0.0593 | 0.7007 ± 0.0158 |
| Largest CV error | 4.1206 | 11.6577 | 3.76 |
| Test RMSE | 0.7208 | 0.6943 | 0.6648 |
| Test mean absolute error | 0.5602 | 0.5413 | 0.5087 |
| Test R² | 0.309 | 0.3589 | 0.4122 |
| Fit on 4256 wines, s | 0.001 | 0.003 | 0.171 |

The random forest had a lower RMSE than the baseline on all 5 folds, by 0.021 to 0.049, and a lower one than `ridge-degree-2` on all 5 folds. `ridge-degree-2` had a lower RMSE than the baseline on 4 folds, by 0.006 to 0.027, and a higher one on fold 1, 0.8571 against 0.7634. On that fold its largest error was 11.66 points; the scores range from 3 to 9, so the prediction lay outside the 0–10 scale of `quality`. On the test wines, `ridge-degree-2` had a lower RMSE than the baseline (0.6943 against 0.7208), while its CV mean was higher (0.7434 against 0.7350).

## The random forest is the chosen model

We chose `random-forest` by the mean CV RMSE, which uses the training wines only: 0.7007, against 0.7350 for the baseline and 0.7434 for `ridge-degree-2`. It also had the lowest RMSE on each fold and the smallest spread over the folds (0.0158), and its largest error (3.76 points) was the smallest of the three. The test wines, which played no part in the choice, also put the random forest first: RMSE 0.6648 against 0.6943 for `ridge-degree-2` and 0.7208 for the baseline, and R² 0.4122 against 0.3589 and 0.309. `src.train` now trains this model (`CHOSEN` in [`src/train.py`](../src/train.py)), and [`artifacts/metrics.json`](../artifacts/metrics.json) has its test metrics next to those of the training mean (RMSE 0.8676).

The result has these limits:

- The comparison used one split seed and one forest seed (both 42); the spread covers the 5 folds of one split, and other seeds were not tried.
- Each model family was run with one configuration: 100 trees with the scikit-learn defaults, and `alpha` 1.0 for both ridge models; no search over `alpha`, the tree depth, or the number of trees was run.
- The test split and CV ranked `ridge-degree-2` and the baseline differently: a test RMSE gap of 0.027 in favor of `ridge-degree-2` became a CV gap of 0.008 against it, so a gap of that size on the 1064 test wines does not order two runs.
- The random forest explains 41% of the test variance of `quality`, with a mean absolute error of 0.51 points on integer scores from 3 to 9.
- The random forest model takes 14.7 MB against 34 KB for the baseline, and its fit took 0.171 s against 0.001 s on the Apple M4 with all 10 cores (`n_jobs=-1`).
- All runs used `data-v2`, which drops the 1177 repeated rows; on `data-v1`, a repeated row can be in both the training and the test split.
