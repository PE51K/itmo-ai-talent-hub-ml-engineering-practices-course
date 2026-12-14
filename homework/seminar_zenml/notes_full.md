# Talk plan: ZenML, a portable MLOps stack

10 minutes: 3 of theory, 6 of demo, 1 of conclusions. Open before the talk: `pipeline.py` in the editor, a terminal in `homework/`, and the dashboard at http://127.0.0.1:8237; the setup is in [README.md](README.md).

## 0:00-1:00 The homework pipeline runs only on my laptop

In the homework, DVC runs my pipeline and MLflow tracks the experiments, and everything runs on my laptop. To train the same model on a Kubernetes cluster or in Vertex AI, I would rewrite the pipeline for Kubeflow or Airflow and keep two versions of it, one for the laptop and one for the cluster. ZenML keeps one pipeline in Python and moves "where it runs" into a configuration called a stack.

On screen: `dvc.yaml`, the laptop version, then [`examples/kubeflow.py`](examples/kubeflow.py), the cluster version for Kubeflow Pipelines. In it, `split`, `build`, and `scores` of `src/` are written again inside the components, because KFP runs each function alone in a container where `src/` is absent, and every output is a file that the next component parses.

## 1:00-3:00 A pipeline is Python functions, a stack is where they run

A step is a Python function with `@step`. ZenML saves each value it returns as an artifact in the artifact store and numbers its versions. A pipeline is a function with `@pipeline`: ZenML builds the graph from which output goes into which input, like Hamilton from the last seminar, only at the level of whole steps.

A stack is a set of components. Two are required: the orchestrator decides where the steps run, and the artifact store keeps their outputs. The others are optional, for example a container registry, an experiment tracker (MLflow, Weights & Biases), a model registry, or a step operator that runs one step on a GPU machine. Each component has flavors: `zenml orchestrator flavor list` in ZenML 0.99.0 shows 19 orchestrators, among them `local`, `local_docker`, `kubernetes`, `kubeflow`, `airflow`, `vertex`, and `sagemaker`; the artifact store has 6 flavors, among them `local`, `s3`, `gcp`, and `azure`. The ZenML server records runs, artifact versions, and stacks; locally it keeps them in SQLite and serves the dashboard.

On screen, `pipeline.py`: the three steps call `split`, `build`, and `scores` from `src/` of the homework, the pipeline body is four lines, and the only line about infrastructure is `DockerSettings` with the path to `pyproject.toml`.

In the terminal, the flavors of each component type, with the integrations that are not installed: 19 orchestrators, 6 artifact stores, 7 container registries, 6 experiment trackers, 10 step operators, and 6 deployers in ZenML 0.99.0.

```sh
export UV_PROJECT=seminar_zenml
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
export ZENML_ANALYTICS_OPT_IN=false

uv run zenml orchestrator flavor list         # where the steps run: local, local_docker, kubernetes, kubeflow, airflow, vertex, sagemaker, and 12 more
uv run zenml artifact-store flavor list       # where the outputs go: local, s3, gcp, azure, b2, digitalocean
uv run zenml container-registry flavor list   # where the images go: default, dockerhub, aws, gcp, azure, github, digitalocean
uv run zenml experiment-tracker flavor list   # mlflow, wandb, neptune, comet, vertex, trackio
uv run zenml step-operator flavor list        # one step on other hardware: sagemaker, vertex, kubernetes, modal, and 6 more
uv run zenml deployer flavor list             # a pipeline as an HTTP service: local, docker, kubernetes, aws, gcp, huggingface
```

An optional component joins a stack the same way, shown and not run: the integration `mlflow` is not installed in `seminar_zenml/.venv`, and a step logs to the tracker only with `@step(experiment_tracker="mlflow")`.

```sh
# uv run zenml integration install mlflow --uv -y                # --uv: installs with uv; -y: no confirmation
# uv run zenml experiment-tracker register mlflow --flavor=mlflow   # mlflow: the name of the new component; local MLflow needs no attributes
# uv run zenml stack update default -e mlflow                     # -e: the experiment tracker of the stack default
```

## 3:00-5:30 Demo 1: the local stack runs the steps and caches them

```sh
export UV_PROJECT=seminar_zenml
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
export ZENML_ANALYTICS_OPT_IN=false

uv run zenml stack set default            # makes default the active stack
uv run zenml stack list                   # every stack; the active one is marked with a dot
uv run python -m seminar_zenml.pipeline   # without --model, the random forest of params.yaml
```

In the terminal: `Using stack: default`, then `Step split_data has started` and `has finished` for each of the 3 steps, and the run took 1.2-2.6 s in my tries. One more line is a warning that the stack does not use the Docker settings: right, the local orchestrator ignores them.

In the dashboard, Runs: the new run `random-forest_<date>_<time>`, column Stack `default`. On its page, the header says Stack `default`, Orchestrator `local`, and the graph (tab DAG) goes from the input `data` through `split_data` to `x_train`, `x_test`, `y_train`, `y_test`, then `train_model`, `model`, `evaluate_model`, `metrics`. A click on `evaluate_model`, tab Metadata: mae 0.5087, r2 0.4122, rmse 0.6648 on the 1064 test rows, the same as `artifacts/metrics.json` from DVC.

```sh
export UV_PROJECT=seminar_zenml
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
export ZENML_ANALYTICS_OPT_IN=false

uv run zenml artifact version list --artifact wine   # --artifact: only the versions of the artifact wine
```

The input `data` is the artifact `wine`, and its version is `eaad720e2e58598b17903e87a60df7bc`, the MD5 of `data/prepared/wine.csv` in `dvc.lock`: DVC versions the data, ZenML takes them from there.

```sh
export UV_PROJECT=seminar_zenml
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
export ZENML_ANALYTICS_OPT_IN=false

uv run python -m seminar_zenml.pipeline
uv run python -m seminar_zenml.pipeline --model ridge-degree-2   # --model: a model of the experiments section of params.yaml
```

The first command prints `Using cached version of step` 3 times and `All steps of the pipeline run were cached`. The second takes `split_data` from the cache and runs only `train_model` and `evaluate_model`; its rmse is 0.6943, worse than the random forest and the same as in `artifacts/experiments.json` from MLflow. In the graph of this run, `split_data` has a different icon than the steps that ran. ZenML builds the cache key from the step code, its parameters, its input artifacts, and the artifact store; DVC compares file hashes in `dvc.lock`.

## 5:30-8:00 Demo 2: the same code runs in Docker

Shown and not run: these commands of [README.md](README.md#set-up-before-the-talk) registered the stack `docker` before the talk, and a second registration fails with `EntityExistsError`.

```sh
# uv run zenml orchestrator register docker --flavor=local_docker --run_args='{"remove": true}'   # a container per step, deleted after the step
# uv run zenml container-registry register registry --flavor=default --uri=localhost:5001       # the address of zenml-registry
# uv run zenml stack register docker -o docker -a default -c registry                          # -o orchestrator, -a artifact store, -c container registry
```

```sh
export UV_PROJECT=seminar_zenml
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
export ZENML_ANALYTICS_OPT_IN=false

uv run zenml stack describe docker                   # the components of the stack docker
uv run zenml stack set docker
uv run python -m seminar_zenml.pipeline --no-cache   # --no-cache: every step runs, without the cache of the local runs
```

`stack describe` shows 3 components: the orchestrator `docker` (flavor `local_docker`), the artifact store `default`, the container registry `registry` at `localhost:5001`. The run took 26 s, and while it runs I explain the log: `Reusing existing build` (the image was built before the talk on top of `zenmldocker/zenml:0.99.0-py3.14`, with the packages of `uv.lock`), `Uploading code` (2.22 MiB of `homework/` go into the artifact store as an archive), and `Running step split_data in Docker` for each step: the container downloads the code and reads its inputs from the same artifact store.

`--no-cache` is needed because both stacks share one artifact store: without it, all 3 steps come from the cache of the local runs. The metrics are the same, rmse 0.6648. In the dashboard, the new run has Stack `docker` and Orchestrator `local_docker`. Between the two runs the code did not change; only `zenml stack set` did.

## 8:00-9:00 A cloud stack differs only in the flavors

The stack for AWS in [`examples/stack_kubernetes.sh`](examples/stack_kubernetes.sh) is registered by the same commands as `docker`, with other flavors: the orchestrator `kubernetes`, the artifact store `s3`, the container registry `aws` (ECR), plus `zenml integration install kubernetes s3 aws` for their packages. Credentials go into a service connector, which each component references by name. The pods report to the ZenML server, so this stack needs a deployed server: with `zenml login --local`, ZenML refuses to run it. I did not run this stack: I have no cluster. The comparison of the two stacks is in [`examples/README.md`](examples/README.md).

Shown and not run: the commands of `stack_kubernetes.sh` need an AWS account, an EKS cluster, and a deployed ZenML server.

```sh
# uv run zenml integration install kubernetes s3 aws --uv -y
# uv run zenml login "$ZENML_SERVER"                                           # a deployed server: the local one refuses remote orchestrators
# uv run zenml service-connector register aws --type aws --auto-configure      # the credentials of the AWS CLI
# uv run zenml orchestrator register eks --flavor=kubernetes                   # a pod per step
# uv run zenml orchestrator connect eks --connector aws --resource-id "$EKS_CLUSTER"
# uv run zenml artifact-store register s3 --flavor=s3 --path="$S3_BUCKET"
# uv run zenml artifact-store connect s3 --connector aws --resource-id "$S3_BUCKET"
# aws ecr create-repository --repository-name zenml
# uv run zenml container-registry register ecr --flavor=aws --uri="$ECR_REGISTRY"
# uv run zenml container-registry connect ecr --connector aws --resource-id "$ECR_REGISTRY"
# uv run zenml stack register eks -o eks -a s3 -c ecr
```
## 9:00-10:00 What I liked and what got in the way

What I liked: the only line about infrastructure in `pipeline.py` is the Docker settings; artifacts, their versions, and the cache come without extra code; the dashboard shows the graph of every run.

What got in the way, all on this project:

- ZenML with the server brought 96 packages into `uv.lock`, so I put it into a separate uv project and did not touch the homework dependencies.
- On macOS, `zenml login --local` does not start without `OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES`, and with colima ZenML does not find Docker without `DOCKER_HOST`.
- Without a container registry in the stack, ZenML rebuilt the image at every run: 85 s instead of 26 s.
- A step with several outputs has to return a literal tuple: `return tuple(split(data))` failed, because ZenML counts the outputs in the `return` line of the source.
- `save_artifact` outside a step stored the DataFrame with cloudpickle until I passed the pandas materializer.

DVC stays for the data versions, and MLflow could be attached to the stack as an experiment tracker; I did not show that.

## After the talk: delete the runs and the pipeline

Both ways keep the stacks, the artifact `wine`, and the image build, so the demo runs again with `Reusing existing build`. Every run, with the pipeline `wine_quality` kept:

```sh
export UV_PROJECT=seminar_zenml
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
export ZENML_ANALYTICS_OPT_IN=false

uv run zenml pipeline runs list   # the runs with their names and ids
# One run: uv run zenml pipeline runs delete RUN_NAME_OR_ID -y
uv run python -c '
from zenml.client import Client
for run in Client().list_pipeline_runs(size=10000).items:
    Client().delete_pipeline_run(run.id)
'
```

The pipeline with all its runs:

```sh
export UV_PROJECT=seminar_zenml
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
export ZENML_ANALYTICS_OPT_IN=false

uv run zenml pipeline list                     # the pipelines
uv run zenml pipeline delete wine_quality -y   # -y: no confirmation
```
