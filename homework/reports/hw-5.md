# HW5: GitLab CI lints, tests, trains, and registers the model, and a lint or test error stops it before training

The continuous integration (CI) pipelines of the GitLab copy of the repository ran on GitLab CE 19.6.4 in Docker on an Apple M4 (10 cores) with macOS 27.3, in a Colima virtual machine with 4 CPUs and 8 GiB of memory, with one GitLab Runner 19.7.0 that starts each job in a Docker container. Every job used the image `ghcr.io/astral-sh/uv:0.10.7-python3.14-trixie` (uv 0.10.7, Python 3.14.3) and the packages of [`uv.lock`](../uv.lock), among them MLflow 3.18.0, DVC 3.67.1, pytest 9.2.0, Ruff 0.17.6, and pre-commit 4.7.0. The data was `data-v2`, 5320 wines. All pipelines ran on 17.12.2026. The links of this report and of the [README](../README.md#check-test-and-train-in-gitlab-ci) lead to that instance at `http://gitlab.localhost:8929` and open only on the machine that runs it; the images are the record of its pages.

## Each requirement has a file, a job, or a page

| Requirement | Where |
|---|---|
| `.gitlab-ci.yml` with the jobs `lint`, `test`, and `smoke-train` | [`.gitlab-ci.yml`](../../.gitlab-ci.yml), with a fourth job `register-model` |
| At least 2 tests of the data and the training | [`tests/test_data.py`](../tests/test_data.py) (2 tests) and [`tests/test_train.py`](../tests/test_train.py) (3 tests) |
| The jobs run the local commands | The jobs run the commands of the [README](../README.md#check-test-and-train-in-gitlab-ci) with the uv and Python versions of the local runs; [same versions and metrics](#ci-and-the-mac-use-the-same-versions-and-commands-and-got-the-same-metrics) |
| GitLab as the MLflow backend through `MLFLOW_TRACKING_URI` and `MLFLOW_TRACKING_TOKEN`, no token in git | Project CI/CD variables; `smoke-train` stops when either is empty; [setup](#the-gitlab-instance-has-one-project-one-runner-and-two-cicd-variables) |
| `smoke-train` logs the parameters, metrics, model, and CI job link to Model experiments | [`src/log_run.py`](../src/log_run.py); [run 7](#smoke-train-logged-run-7-with-6-parameters-6-metrics-9-files-and-a-link-to-job-28) |
| The best model is version 0.1.0 in the Model registry | [`src/register.py`](../src/register.py); [version 0.1.0](#version-010-has-the-model-files-the-metrics-and-a-description-of-the-dataset) |
| `smoke-train` keeps `metrics.json` as a CI artifact | `artifacts:` of `smoke-train`; [job 28](#smoke-train-logged-run-7-with-6-parameters-6-metrics-9-files-and-a-link-to-job-28) |
| The pipeline fails on a lint, test, or training error | [Pipelines 5 and 6](#a-lint-error-or-a-failing-test-failed-the-pipeline-and-smoke-train-did-not-start) |
| The README links to the last successful pipeline | [README](../README.md#check-test-and-train-in-gitlab-ci) and the [repository README](../../README.md) |
| The pipeline, the run, the metrics, the artifacts, and the model version | The sections below |

## The GitLab instance has one project, one runner, and two CI/CD variables

GitLab ran with the settings of the GitLab guide for memory-constrained environments (`puma['worker_processes'] = 0`, `sidekiq['concurrency'] = 10`, no Prometheus), and its container used 3.0 GiB of memory with no job running:

| Part | Setting |
|---|---|
| GitLab | Container `gitlab/gitlab-ce:19.6.4-ce.0`, external URL `http://gitlab.localhost:8929`, in the Docker network `gitlab-net` |
| Project | `root/itmo-ai-talent-hub-ml-engineering-practices-course`, ID 1, public; Model experiments and the Model registry open to everyone with access to the project (`model_experiments_access_level` and `model_registry_access_level` set to `enabled`; a new project has them `private`) |
| Runner | Container `gitlab/gitlab-runner`, a project runner with the Docker executor, 2 concurrent jobs, job containers in `gitlab-net`, clone URL `http://gitlab:8929`: git's libcurl resolves every `*.localhost` name to the loopback address, so a job container cannot clone from `gitlab.localhost` |
| `MLFLOW_TRACKING_URI` | `http://gitlab.localhost:8929/api/v4/projects/1/ml/mlflow`, visible; Python in the job containers resolves `gitlab.localhost` through the DNS of `gitlab-net` |
| `MLFLOW_TRACKING_TOKEN` | A project access token `mlflow-ci` with the Developer role and the `api` scope, masked and hidden, not protected, so the pipelines of other branches also log their runs |

## Pipeline 8 passed the four jobs in 40 s

Pipeline 8 ran for commit `9a52bea` on `main`. Each job needs the jobs before it, so `smoke-train` starts only after `lint` and `test` passed, and `register-model` only after `smoke-train`:

| Job | Needs | Duration in pipeline 8 | Duration in pipeline 2 |
|---|---|---|---|
| `lint` | None | 7.7 s | 192.0 s |
| `test` | None | 13.6 s | 208.8 s |
| `smoke-train` | `lint`, `test` | 16.4 s | 16.3 s |
| `register-model` | `smoke-train` | 10.1 s | Failed, see [GitLab differences](#gitlabs-mlflow-api-differs-from-an-mlflow-server-in-four-places) |

In pipeline 2, the first one, `lint` and `test` started with an empty cache and downloaded the 164 packages that `uv sync` installs; `smoke-train` started after them with their cache. From then on the GitLab cache held the packages, and `uv sync --locked` installed them in 126 ms (log of job 26). GitLab keeps separate caches for protected and unprotected branches, so the first pipelines of the branch `hw5-quality-gate` below downloaded the packages again.

![Pipeline 8 with the jobs grouped by their needs: lint and test lead to smoke-train, smoke-train to register-model, all passed](images/hw-5-pipeline.png)

## A lint error or a failing test failed the pipeline, and smoke-train did not start

Three commits on the branch `hw5-quality-gate` broke and restored the code; `register-model` runs on `main` only, so the branch pipelines end with `smoke-train`:

| Pipeline | Commit | Change | `lint` | `test` | `smoke-train` | Pipeline |
|---|---|---|---|---|---|---|
| 5 | `c13c275` | `import os` in `src/train.py` without a use | Failed: Ruff F401, `os` imported but unused | Passed | Skipped | Failed |
| 6 | `061439c` | The import removed; `src/prepare.py` of `data-v1`, which keeps repeated rows | Passed | Failed: 2 of 5 tests, `prepare` wrote 6497 rows with repeats | Skipped | Failed |
| 7 | `c72edeb` | `src/prepare.py` of `data-v2` restored | Passed | Passed | Passed | Passed |

A training error fails `smoke-train` in the same way: `dvc repro` stops at a failing stage and exits with an error, as [HW4](hw-4.md#a-failing-train-stage-stops-the-pipeline-before-evaluate-and-keeps-the-last-dvclock-and-metrics) showed for the `train` stage, and GitLab then does not start `register-model`.

![The pipelines of the branch: 5 and 6 failed in the check stage and skipped the train stage, 7 and the main pipelines 4 and 8 passed](images/hw-5-quality-gate.png)

## smoke-train logged run 7 with 6 parameters, 6 metrics, 9 files, and a link to job 28

`src.log_run` in job 28 logged the run `random_forest` (run 7 of the experiment `wine-quality`) with the tags `data_version` = `data-v2`, `data_md5`, `git_commit` = `9a52bea`, `gitlab.CI_JOB_ID` = `28`, `ci_job_url`, and `ci_pipeline_url`. GitLab linked the run to job 28 and shows the job `smoke-train` under CI Info. The run has 9 files: the 7 files that `mlflow.sklearn.save_model` writes (`MLmodel`, `model.skops` of 14.08 MiB, the environment files, the input examples), `metrics.json`, and `dataset.json`. Before the job ended, `src.log_run` downloaded the files, loaded the model, and compared its predictions on the 1064 test rows with those of `artifacts/model.pkl`. The job kept 3 artifacts for 30 days, in a 2.8 MB archive: `artifacts/metrics.json`, `artifacts/model.pkl`, and `data/prepared/wine.csv`.

![Run 7: tags with the CI job, the 6 parameters, CI Info with the job smoke-train, the 6 metrics, and the 9 files](images/hw-5-run.png)

## Version 0.1.0 has the model files, the metrics, and a description of the dataset

`src.register 0.1.0` in job 29 created the model `wine-quality-regressor` and its version 0.1.0 with the same parameters, metrics, tags, and 9 files as run 7, and GitLab linked the version to the job `register-model`. The version card describes the model and the data: the `train` model of `params.yaml` (a random forest of 100 trees), UCI Wine Quality `data-v2` with its source, license (CC BY 4.0), 5320 wines (1359 red, 3961 white), the 12 features and the target `quality`, the MD5 of `data/prepared/wine.csv`, the split seed, the test metrics, the commit, and the CI job. On the 1064 test wines the model has a root mean squared error (RMSE) of 0.6648, a mean absolute error (MAE) of 0.5087, and R² 0.4122, against RMSE 0.8676 of the training mean. A later pipeline on `main` keeps version 0.1.0, because `src.register` does not replace an existing version.

![Version 0.1.0: the version card with the dataset description and the CI job, then CI Info with the job register-model, the parameters, the tags, and the 6 metrics](images/hw-5-registry.png)

## CI and the Mac use the same versions and commands, and got the same metrics

The CI image has uv 0.10.7 and Python 3.14.3, the versions on the Mac, and `uv sync --locked` installs the package versions of `uv.lock` or stops if `pyproject.toml` has changed since the lock. The jobs run `uv run pre-commit run --all-files`, `uv run pytest`, `uv run dvc repro`, and the two MLflow scripts, the commands of the [README](../README.md); `dvc repro --force` in `smoke-train` also reruns `evaluate`, which a fresh clone would skip. The `metrics.json` of job 28, computed on Linux aarch64, equals the committed `artifacts/metrics.json` from the Mac in every metric (test RMSE 0.6648, MAE 0.5087, R² 0.4122; training mean RMSE 0.8676, MAE 0.6942, R² -0.0011) and differs only in the `platform` field, and the `data/prepared/wine.csv` of job 28 has the MD5 `eaad720e2e58598b17903e87a60df7bc` of `data-v2`.

## GitLab's MLflow API differs from an MLflow server in four places

| Difference | Consequence in this project |
|---|---|
| No `search_registered_models` in the [supported methods](https://docs.gitlab.com/user/project/ml/experiment_tracking/mlflow_client/) | `src.register` looks the model up with `get_registered_model`; a missing model and a missing version both return `RESOURCE_DOES_NOT_EXIST` |
| The run of a model version has the HTTP artifact URI `.../packages/ml_models/<id>/files/`, which `list_artifacts` of MLflow 3.18.0 cannot split | `register-model` of pipeline 2 uploaded the files and then failed in `download_artifacts`; `src.register` now downloads the version through `models:/wine-quality-regressor/0.1.0` |
| `ModelVersion.version` holds GitLab's own number of the version (1, 2, ...), and the semantic version is in the tag `gitlab.version` | `src.register` prints the version it was given |
| The run page shows the CI job only to signed-in users (`job_info` of `Ml::CandidateDetailsPresenter`) | A visitor who is not signed in sees "Run not linked to a CI build" for a linked run; the images were taken signed in as `root` |
