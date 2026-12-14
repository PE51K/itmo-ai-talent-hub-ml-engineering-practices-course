# Talk run sheet: ZenML, a portable MLOps stack

- [notes_full.md](notes_full.md)
- [README.md](README.md#set-up-before-the-talk)
- [Dashboard](http://127.0.0.1:8237/projects/default/runs)

## Two versions of the pipeline

- [`../dvc.yaml`](../dvc.yaml)
- [`examples/kubeflow.py`](examples/kubeflow.py)

## Steps, pipeline, stack

[`pipeline.py`](pipeline.py)

```sh
export UV_PROJECT=seminar_zenml
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
export ZENML_ANALYTICS_OPT_IN=false

uv run zenml orchestrator flavor list
uv run zenml artifact-store flavor list
uv run zenml container-registry flavor list
uv run zenml experiment-tracker flavor list
uv run zenml step-operator flavor list
uv run zenml deployer flavor list
```

```sh
# uv run zenml integration install mlflow --uv -y
# uv run zenml experiment-tracker register mlflow --flavor=mlflow
# uv run zenml stack update default -e mlflow
```

## Demo 1: the local stack

```sh
export UV_PROJECT=seminar_zenml
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
export ZENML_ANALYTICS_OPT_IN=false

uv run zenml stack set default
uv run zenml stack list
uv run python -m seminar_zenml.pipeline
```

[Runs](http://127.0.0.1:8237/projects/default/runs)

```sh
export UV_PROJECT=seminar_zenml
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
export ZENML_ANALYTICS_OPT_IN=false

uv run zenml artifact version list --artifact wine
uv run python -m seminar_zenml.pipeline
uv run python -m seminar_zenml.pipeline --model ridge-degree-2
```

[Runs](http://127.0.0.1:8237/projects/default/runs)

## Demo 2: the Docker stack

```sh
# uv run zenml orchestrator register docker --flavor=local_docker --run_args='{"remove": true}'
# uv run zenml container-registry register registry --flavor=default --uri=localhost:5001
# uv run zenml stack register docker -o docker -a default -c registry
```

```sh
export UV_PROJECT=seminar_zenml
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
export ZENML_ANALYTICS_OPT_IN=false

uv run zenml stack describe docker
uv run zenml stack set docker
uv run python -m seminar_zenml.pipeline --no-cache
```

[Runs](http://127.0.0.1:8237/projects/default/runs)

## The Kubernetes stack

[`examples/stack_kubernetes.sh`](examples/stack_kubernetes.sh)

```sh
# uv run zenml integration install kubernetes s3 aws --uv -y
# uv run zenml login "$ZENML_SERVER"
# uv run zenml service-connector register aws --type aws --auto-configure
# uv run zenml orchestrator register eks --flavor=kubernetes
# uv run zenml orchestrator connect eks --connector aws --resource-id "$EKS_CLUSTER"
# uv run zenml artifact-store register s3 --flavor=s3 --path="$S3_BUCKET"
# uv run zenml artifact-store connect s3 --connector aws --resource-id "$S3_BUCKET"
# aws ecr create-repository --repository-name zenml
# uv run zenml container-registry register ecr --flavor=aws --uri="$ECR_REGISTRY"
# uv run zenml container-registry connect ecr --connector aws --resource-id "$ECR_REGISTRY"
# uv run zenml stack register eks -o eks -a s3 -c ecr
```

[`examples/README.md`](examples/README.md#with-zenml-the-code-stays-the-same-and-only-the-stack-changes)

## What I liked and what got in the way

[notes_full.md](notes_full.md#900-1000-what-i-liked-and-what-got-in-the-way)

## Delete every run and keep the pipeline

```sh
export UV_PROJECT=seminar_zenml
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
export ZENML_ANALYTICS_OPT_IN=false

uv run zenml pipeline runs list
# One run: uv run zenml pipeline runs delete RUN_NAME_OR_ID -y
uv run python -c '
from zenml.client import Client
for run in Client().list_pipeline_runs(size=10000).items:
    Client().delete_pipeline_run(run.id)
'
```

## Delete the pipeline with all its runs

```sh
export UV_PROJECT=seminar_zenml
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
export ZENML_ANALYTICS_OPT_IN=false

uv run zenml pipeline list
uv run zenml pipeline delete wine_quality -y
```
