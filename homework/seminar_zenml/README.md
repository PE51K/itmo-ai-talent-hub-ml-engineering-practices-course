# ZenML pipeline over the homework code

[`pipeline.py`](pipeline.py) runs the split, the training, and the scoring of [`src/train.py`](../src/train.py) and [`src/evaluate.py`](../src/evaluate.py) as a ZenML pipeline of three steps, and the same file runs on two ZenML stacks: `default` runs the steps in the local Python process, `docker` runs each step in its own Docker container. The folder is a separate uv project with ZenML 0.99.0, so the 96 packages of its `uv.lock` stay out of `homework/uv.lock`. [`notes_full.md`](notes_full.md) is the plan of the 10-minute seminar talk "ZenML: переносимый MLOps-stack" on this code, and [`notes.md`](notes.md) lists only what the talk opens and runs, in order.

| File | Content |
|---|---|
| [`pipeline.py`](pipeline.py) | Steps `split_data`, `train_model`, and `evaluate_model`, the pipeline `wine_quality`, and its command line |
| [`pyproject.toml`](pyproject.toml), [`uv.lock`](uv.lock) | ZenML with the local server, pandas, PyArrow, scikit-learn, and PyYAML; the Docker image installs the versions of `uv.lock` |
| [`notes_full.md`](notes_full.md) | What to say and show in the talk, minute by minute |
| [`notes.md`](notes.md) | The files, commands, and dashboard pages of the talk, in order |
| [`examples/`](examples/README.md) | ZenML from the start: its abstractions, the Kubeflow version of the pipeline without ZenML, and a local and a Kubernetes stack for `pipeline.py` |

## Data, parameters, and cache

`pipeline.py` reads `data/prepared/wine.csv`, the output of the DVC stage `prepare`, and saves it as the ZenML artifact `wine` once, with the file's MD5 as the version; `dvc.lock` lists the same MD5. The pipeline reads this artifact from the artifact store, so a step in a container needs no access to `data/`. `--model` picks a model from the `experiments` section of [`params.yaml`](../params.yaml): `baseline`, `ridge-degree-2`, or `random-forest` (the default). Each step saves its outputs as artifacts (`x_train`, `x_test`, `y_train`, `y_test`, `model`, `metrics`), and `evaluate_model` also logs the root mean squared error (RMSE), the mean absolute error (MAE), and R² on the 1064 test rows as metadata of its step.

ZenML skips a step whose code, parameters, and inputs match an earlier run in the same artifact store and reuses that run's outputs; `--no-cache` runs every step. Both stacks use the artifact store `default`, so without `--no-cache` the `docker` stack takes every step from the cache of the local runs.

## Set up before the talk

Every command runs from `homework/`: `src.train` reads `params.yaml` from the current folder, and `zenml init` makes `homework/` the source root, from which steps import `src`. Docker must be running; here it runs in colima.

```sh
cd homework
export UV_PROJECT=seminar_zenml                  # uv run uses seminar_zenml/.venv
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES   # zenml login --local refuses to start on macOS without it
export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock   # colima only: ZenML ignores the docker context
export ZENML_ANALYTICS_OPT_IN=false              # ZenML sends no usage events

uv sync --locked                                 # --locked: fails instead of changing uv.lock
uv run zenml init                                # creates .zen/, which keeps the active stack of homework/
uv run zenml login --local                       # --local: starts a local server, with the dashboard at http://127.0.0.1:8237
# -d: in the background; --name: the name for docker start and docker rm; -p: port 5000 of the
# registry at 127.0.0.1:5001 of the laptop; registry:3: the image of the Docker registry, version 3
docker run -d --name zenml-registry -p 127.0.0.1:5001:5000 registry:3
# docker: the name of the new orchestrator; --flavor=local_docker: a container per step;
# --run_args: the arguments of docker run for each step, remove deletes the container after the step
uv run zenml orchestrator register docker --flavor=local_docker --run_args='{"remove": true}'
# registry: the name of the new component; --flavor=default: any registry by its address; --uri: the address of zenml-registry
uv run zenml container-registry register registry --flavor=default --uri=localhost:5001
# docker: the name of the new stack; -o: its orchestrator, -a: its artifact store, -c: its container registry, each by name
uv run zenml stack register docker -o docker -a default -c registry
uv run zenml stack set docker                        # makes docker the active stack of homework/
uv run python -m seminar_zenml.pipeline --no-cache   # --no-cache: every step runs; builds the image and pushes it to zenml-registry
uv run zenml pipeline delete wine_quality -y         # -y: no confirmation; deletes this run, so the first run of the talk runs every step
```

A component is registered as `zenml <type> register NAME --flavor=FLAVOR`: NAME is the name by which a stack refers to the component, the flavor is its implementation, and the other `--attribute=value` pairs set attributes of the flavor, such as `run_args` and `uri`; `zenml <type> flavor list` lists the flavors of a type. `zenml stack register NAME` puts components together by their names: `-o` the orchestrator, `-a` the artifact store, `-c` the container registry. `-y` skips a confirmation, and `python -m` runs a module with the current folder on the import path, so `pipeline.py` imports `src`.

The orchestrator `docker` deletes each step container after the step ends (`remove`). ZenML reuses a build only when the stack has a container registry: without one, it rebuilt the image at every run, and each run took 85 s. `zenml pipeline build` does not work here, because the pipeline has parameters without defaults; the first run builds the image instead, and the build stays after `zenml pipeline delete`.

On the first visit, the dashboard asks for a name and a work email before it shows the runs. After a restart of the Mac, these commands start the server and the registry again with their data; colima starts at login as a Homebrew service:

```sh
export UV_PROJECT=seminar_zenml
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
export ZENML_ANALYTICS_OPT_IN=false

uv run zenml login --local    # --local: starts the local server with its data
docker start zenml-registry   # starts the stopped container by its name
```

## Run on both stacks

```sh
export UV_PROJECT=seminar_zenml
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
export ZENML_ANALYTICS_OPT_IN=false

uv run zenml stack set default                                   # makes default the active stack
uv run python -m seminar_zenml.pipeline                          # all 3 steps run
uv run python -m seminar_zenml.pipeline                          # all 3 steps come from the cache
uv run python -m seminar_zenml.pipeline --model ridge-degree-2   # --model: a model of params.yaml; split_data comes from the cache
uv run zenml stack describe docker                               # the components of the stack docker
uv run zenml stack set docker
uv run python -m seminar_zenml.pipeline --no-cache               # --no-cache: every step runs, each in its own container
```

The runs took these times on a Mac with Apple M4, with colima at 4 CPUs and 8 GB; the time is the wall time of the command, with the start of uv and ZenML.

| Command | Stack | Steps that ran | Time | Test RMSE |
|---|---|---|---|---|
| `pipeline` | `default` | 3 | 6.0 s | 0.6648 |
| `pipeline`, again | `default` | none, all cached | 2.0 s | 0.6648 |
| `pipeline --model ridge-degree-2` | `default` | `train_model`, `evaluate_model` | 2.1 s | 0.6943 |
| `pipeline --no-cache`, image built and pushed | `docker` | 3 | 91 s | 0.6648 |
| `pipeline --no-cache`, image reused | `docker` | 3 | 26 s | 0.6648 |

On both stacks the random forest has the test errors of [`artifacts/metrics.json`](../artifacts/metrics.json), RMSE 0.6648, MAE 0.5087, and R² 0.4122, and the ridge regression of degree 2 has the test RMSE of its MLflow run in [`artifacts/experiments.json`](../artifacts/experiments.json).

## Reset

```sh
export UV_PROJECT=seminar_zenml
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
export ZENML_ANALYTICS_OPT_IN=false

uv run zenml clean -y                                       # -y: no confirmation; stops the server, deletes .zen/ and every ZenML run, artifact, and stack
docker rm -f zenml-registry                                 # -f: deletes the container even while it runs
docker rmi localhost:5001/zenml:wine_quality-orchestrator   # deletes the image of the pipeline
```
