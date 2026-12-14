# ZenML from the start: one pipeline, a stack for each place it runs

ZenML separates what a pipeline computes, written once in Python, from where it runs, which a stack sets outside the code. The files here show both sides on the wine-quality pipeline of [`../pipeline.py`](../pipeline.py): the second version of the code that a cluster needs without ZenML, and the two stacks that run the one version with ZenML.

| File | Content |
|---|---|
| [`kubeflow.py`](kubeflow.py) | The pipeline written again for Kubeflow Pipelines without ZenML: the cluster version of the homework pipeline |
| [`stack_local.sh`](stack_local.sh) | Commands that register a local stack and run `pipeline.py` on it |
| [`stack_kubernetes.sh`](stack_kubernetes.sh) | Commands that register a stack on AWS (EKS cluster, S3 bucket, ECR registry) and run the same `pipeline.py` on it |
| [`inspect_runs.py`](inspect_runs.py) | Reads the runs, their stacks, steps, and artifacts through the ZenML Python client |

## ZenML is a Python framework that runs one pipeline on interchangeable infrastructure

ZenML ([GitHub](https://github.com/zenml-io/zenml), [docs](https://docs.zenml.io/), Apache-2.0, version 0.99.0 here) has three parts. The Python library has the decorators `@step` and `@pipeline`. The server stores every run, artifact version, and stack, and serves the dashboard. The stack components run the steps and store their outputs. ZenML schedules no containers itself: the orchestrator of the stack does, and ZenML turns the pipeline into its jobs, for example one pod per step on Kubernetes ([docs](https://docs.zenml.io/stacks/stack-components/orchestrators/kubernetes)).

In the homework, DVC runs the stages as shell commands on the laptop and MLflow logs the experiments. In `pipeline.py`, ZenML runs the steps and records their runs and outputs, and DVC still versions the data: the artifact `wine` has the MD5 of `data/prepared/wine.csv` from `dvc.lock` as its version.

## The main abstractions are the step, the pipeline, the artifact, and the stack

Each abstraction below occurs in this project; the [core concepts page](https://docs.zenml.io/getting-started/core-concepts) groups them into development (steps, pipelines, artifacts, materializers, settings), execution (stacks, components, flavors), and management (the server).

| Abstraction | What it is | In this project |
|---|---|---|
| Step | A Python function with `@step`. Each call in a run is a step run with a status, logs, inputs, and outputs | `split_data`, `train_model`, `evaluate_model` in `pipeline.py` |
| Pipeline | A function with `@pipeline` whose body calls steps. ZenML builds the graph (DAG) from which output goes into which input; a call of the pipeline starts a run on the active stack | `wine_quality` in `pipeline.py` |
| Artifact, artifact version | A value that a step returns, saved in the artifact store. Each run that produces it adds a version | outputs `x_train`, `x_test`, `y_train`, `y_test`, `model`, `metrics`; the input `wine`, saved by `save_data` |
| Materializer | The class that saves a value of one type to the artifact store and loads it back | `PandasMaterializer` in `save_data` |
| Cache | A step whose code, parameters, inputs, and artifact store match an earlier step run takes that run's outputs and does not run | status `cached` of `split_data` in the output of `inspect_runs.py` |
| Metadata | Key-value pairs attached to a step run, an artifact version, or a run | `log_metadata` in `evaluate_model`; tab Metadata of the step in the dashboard |
| Stack | The set of components that a run uses; `zenml stack set` picks the active one | `stack_local.sh`, `stack_kubernetes.sh`, the stack `docker` of [`../README.md`](../README.md#set-up-before-the-talk) |
| Stack component, flavor | One part of a stack by its type (orchestrator, artifact store, container registry, image builder, step operator, experiment tracker, and others) and its implementation, the flavor: `local`, `local_docker`, `kubernetes`, `s3`, `aws` | `zenml orchestrator flavor list` |
| Settings | Configuration of a run that a component reads: `DockerSettings` for the image, `ResourceSettings` for CPU and memory, `KubernetesOrchestratorSettings` for the pods | `DOCKER` in `pipeline.py` |
| Service connector | Credentials to a cloud account or a cluster, kept by the server; a component references the connector and holds no keys | `stack_kubernetes.sh` |
| Server, dashboard | Stores the records above; `zenml login --local` runs it on the laptop over SQLite | the links in the last section |
| Client | `zenml.client.Client`, the Python API of the server | `inspect_runs.py`; `save_data` in `pipeline.py` |

## Without ZenML, the laptop and the cluster need two versions of the pipeline

The laptop version is the homework: [`dvc.yaml`](../../dvc.yaml) runs `python -m src.train` and `python -m src.evaluate`, which call `split`, `build`, and `scores` of [`src/`](../../src) and pass the model through `artifacts/model.pkl` on the disk.

The cluster version is [`kubeflow.py`](kubeflow.py), for Kubernetes with Kubeflow Pipelines (KFP), 122 lines against the 83 of `pipeline.py`. It differs from the laptop version in five places:

- KFP runs the source of each function alone in a container of `python:3.14-slim` ([docs](https://www.kubeflow.org/docs/components/pipelines/user-guides/components/lightweight-python-components/)), so the components cannot import `src/`: `split`, `build`, and `scores` are written there again, and a change in `src/train.py` reaches the cluster only when copied by hand.
- Each output is a file at a path that KFP gives: the components write CSV and pickle files, and the next component parses them.
- The data has to be in object storage before the run: the pipeline takes the parameter `data_uri`, and `dsl.importer` reads the file from there.
- Parameters pass through the compiled YAML. As a dict, `n_estimators: 100` compiled to `100.0`, which scikit-learn 1.10.0 rejects, so `params` is a JSON string.
- A run starts in two moves: `kubeflow.py` compiles a YAML file, and the KFP UI or `kfp.Client` submits it to the cluster.

With kfp 2.18.3, `kubeflow.py` compiled for `random-forest` and `ridge-degree-2`. Its component functions, called directly on local files, gave the random forest a root mean squared error (RMSE) of 0.6648, a mean absolute error of 0.5087, and R² 0.4122 on the 1064 test rows, the values of [`artifacts/metrics.json`](../../artifacts/metrics.json), and the ridge regression of degree 2 RMSE 0.6943, the value of [`artifacts/experiments.json`](../../artifacts/experiments.json). I did not run it on a cluster: I have none. ZenML also has an orchestrator flavor `kubeflow`, which runs `pipeline.py` on a KFP cluster without `kubeflow.py`.

## With ZenML, the code stays the same and only the stack changes

`pipeline.py` is the one version for both places; [`stack_local.sh`](stack_local.sh) and [`stack_kubernetes.sh`](stack_kubernetes.sh) register the two stacks, and `zenml stack set` switches between them. The stack `docker` of [`../README.md`](../README.md#set-up-before-the-talk), which the talk shows, sits between them: each step runs in its own container, on the laptop.

| | Local stack | Kubernetes stack on AWS |
|---|---|---|
| Orchestrator | `local`: the steps run one after another in the process of `python -m seminar_zenml.pipeline` | `kubernetes`: an orchestrator pod in the namespace `zenml` starts one pod per step |
| Artifact store | `local`: a folder in the ZenML config folder | `s3`: a bucket that the laptop and the pods both reach |
| Container registry | none | `aws`: ECR, from which the cluster pulls the image |
| Image | none: the steps import the code from the disk | built from `zenmldocker/zenml:0.99.0-py3.14` with the packages of `pyproject.toml` and of the integrations, and reused while they stay the same; the code goes to the artifact store as an archive |
| Credentials | none | the service connector `aws`, made from the AWS CLI login of the laptop |
| ZenML server | the local server of `zenml login --local` | a deployed server that the pods reach, for example from the [Helm chart](https://docs.zenml.io/getting-started/deploying-zenml/deploy-with-helm) |
| Code of the pipeline | `seminar_zenml/pipeline.py` | the same file |

The server row is a hard requirement: before a run, ZenML raises an error when the stack has a remote orchestrator and the server is local (`Stack.prepare_pipeline_submission` in `zenml/stack/stack.py`), because the pods report each step to the server. A step that needs more memory on the cluster gets `settings={"orchestrator.kubernetes": KubernetesOrchestratorSettings(...)}` in its decorator. ZenML applies settings under a key `<component type>.<flavor>` only on a stack with that flavor; the local stack skips them with the message "Not including stack component settings with key orchestrator.kubernetes", so `pipeline.py` still runs on both stacks.

`stack_local.sh` ran in a separate ZenML config: the run took 0.97 s by the ZenML log, and the whole script 8.3 s on a Mac with Apple M4. In a separate config with the packages of the integrations `kubernetes`, `s3`, and `aws`, the commands of `stack_kubernetes.sh` that register the orchestrator, the artifact store, the container registry, and the stack ran without errors. At the orchestrator, ZenML warned that a remote component cannot reach the local database. The connector, the image push, and the run need an AWS account; I did not run them.

## Run the examples

Every command runs from `homework/`. Without `UV_PROJECT=seminar_zenml`, `uv run` uses the environment of `homework/`, which has no ZenML, and every command that imports ZenML fails with `ModuleNotFoundError: No module named 'zenml'`; `kubeflow.py` imports only `kfp` and `src/`, so it runs in either environment; the other variables are explained in [`../README.md`](../README.md#set-up-before-the-talk). The two scripts set the variables and go to `homework/` themselves.

```sh
export UV_PROJECT=seminar_zenml
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
export ZENML_ANALYTICS_OPT_IN=false

uv run python -m seminar_zenml.examples.inspect_runs   # the last 5 runs, then the steps and outputs of the newest
bash seminar_zenml/examples/stack_local.sh             # registers the stack laptop, makes it active, runs the pipeline
# --with: kfp for this command only, outside uv.lock; the argument is the YAML file to write.
# The command only compiles the pipeline; a cluster with Kubeflow Pipelines runs the YAML file.
uv run --with kfp==2.18.3 python -m seminar_zenml.examples.kubeflow /tmp/wine_quality.yaml
```

`stack_local.sh` leaves a run of `wine_quality` and the active stack `laptop`, and a second run of the script fails with `EntityExistsError` on the orchestrator `laptop`; these commands return the state that the talk starts from:

```sh
export UV_PROJECT=seminar_zenml
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
export ZENML_ANALYTICS_OPT_IN=false

uv run zenml stack set default
uv run zenml pipeline delete wine_quality -y   # -y: no confirmation
uv run zenml stack delete laptop -y            # -y: no confirmation; without -r the components of the stack stay
uv run zenml orchestrator delete laptop
```

After a run with `--model ridge-degree-2`, `inspect_runs.py` printed `split_data: cached`, the model as a scikit-learn `Pipeline` of `PolynomialFeatures`, `StandardScaler`, and `Ridge`, and the metrics with RMSE 0.6943.

## Where to look: dashboard, command line, and docs

The local server serves the dashboard; these commands start it:

```sh
export UV_PROJECT=seminar_zenml
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
export ZENML_ANALYTICS_OPT_IN=false

uv run zenml login --local   # --local: starts a local server in the background and connects to it
```

The Runs and Pipelines pages stay empty until the first run, and the Artifacts and Models pages in the open-source version only advertise ZenML Pro and name the commands `zenml artifact list` and `zenml model list`, so the artifacts are seen through the command line or `inspect_runs.py`. The Deployments page lists pipelines that `zenml pipeline deploy` runs as HTTP services through the deployer of the stack; it is empty here.

| Page | Address | Content |
|---|---|---|
| Runs | http://127.0.0.1:8237/projects/default/runs | Every run with its stack; a run page has the graph (tab DAG), the logs, and the metadata of each step |
| Pipelines | http://127.0.0.1:8237/projects/default/pipelines | The pipeline `wine_quality` with its runs |
| Stacks | http://127.0.0.1:8237/stacks | The stacks `default` and `docker`; a stack page lists its components and flavors |
| Components | http://127.0.0.1:8237/components | Every component with its type and flavor |
| Connectors | http://127.0.0.1:8237/settings/connectors | Service connectors; none on the laptop |

The same records are on the command line:

```sh
export UV_PROJECT=seminar_zenml
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
export ZENML_ANALYTICS_OPT_IN=false

uv run zenml stack describe                          # the components of the active stack
uv run zenml pipeline runs list                      # the runs
uv run zenml artifact version list --artifact wine   # --artifact: the versions of the artifact wine, the data
uv run zenml orchestrator flavor list                # the orchestrators that a stack can use
```

| Topic | Docs page |
|---|---|
| Core concepts | https://docs.zenml.io/getting-started/core-concepts |
| Steps and pipelines | https://docs.zenml.io/concepts/steps_and_pipelines |
| Settings and run configuration | https://docs.zenml.io/concepts/steps_and_pipelines/configuration |
| Artifacts and materializers | https://docs.zenml.io/concepts/artifacts |
| Docker images of a run | https://docs.zenml.io/concepts/containerization |
| Stacks and components | https://docs.zenml.io/stacks |
| Kubernetes orchestrator | https://docs.zenml.io/stacks/stack-components/orchestrators/kubernetes |
| S3 artifact store | https://docs.zenml.io/stacks/stack-components/artifact-stores/s3 |
| ECR container registry | https://docs.zenml.io/stacks/stack-components/container-registries/aws |
| Service connectors | https://docs.zenml.io/stacks/service-connectors/auth-management |
| Deploying the server | https://docs.zenml.io/getting-started/deploying-zenml/deploy-with-helm |
