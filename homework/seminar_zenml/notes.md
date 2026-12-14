# Talk run sheet: ZenML, a portable MLOps stack

The talk with its text is [notes_full.md](notes_full.md); the setup is in [README.md](README.md#set-up-before-the-talk). Open before the talk: `pipeline.py` in the editor, a terminal in `homework/`, and the dashboard at http://127.0.0.1:8237/projects/default/runs.

## 0:00-1:00 Two versions of the pipeline

1. [`../dvc.yaml`](../dvc.yaml)
2. [`examples/kubeflow.py`](examples/kubeflow.py)

## 1:00-3:00 Steps, pipeline, stack

1. [`pipeline.py`](pipeline.py)
2. Terminal:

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

3. Show, do not run:

   ```sh
   # uv run zenml integration install mlflow --uv -y
   # uv run zenml experiment-tracker register mlflow --flavor=mlflow
   # uv run zenml stack update default -e mlflow
   ```

## 3:00-5:30 Demo 1: the local stack

1. Terminal:

   ```sh
   export UV_PROJECT=seminar_zenml
   export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
   export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
   export ZENML_ANALYTICS_OPT_IN=false

   uv run zenml stack set default
   uv run zenml stack list
   uv run python -m seminar_zenml.pipeline
   ```

2. Dashboard, [Runs](http://127.0.0.1:8237/projects/default/runs): the run `random-forest_<date>_<time>`, tab DAG, then `evaluate_model`, tab Metadata.
3. Terminal:

   ```sh
   export UV_PROJECT=seminar_zenml
   export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
   export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
   export ZENML_ANALYTICS_OPT_IN=false

   uv run zenml artifact version list --artifact wine
   uv run python -m seminar_zenml.pipeline
   uv run python -m seminar_zenml.pipeline --model ridge-degree-2
   ```

4. Dashboard, [Runs](http://127.0.0.1:8237/projects/default/runs): the run `ridge-degree-2_<date>_<time>`, tab DAG.

## 5:30-8:00 Demo 2: the Docker stack

1. Show, do not run:

   ```sh
   # uv run zenml orchestrator register docker --flavor=local_docker --run_args='{"remove": true}'
   # uv run zenml container-registry register registry --flavor=default --uri=localhost:5001
   # uv run zenml stack register docker -o docker -a default -c registry
   ```

2. Terminal:

   ```sh
   export UV_PROJECT=seminar_zenml
   export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
   export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
   export ZENML_ANALYTICS_OPT_IN=false

   uv run zenml stack describe docker
   uv run zenml stack set docker
   uv run python -m seminar_zenml.pipeline --no-cache
   ```

3. Dashboard, [Runs](http://127.0.0.1:8237/projects/default/runs): the newest run, its header with Stack `docker` and Orchestrator `local_docker`.

## 8:00-9:00 The Kubernetes stack

1. [`examples/stack_kubernetes.sh`](examples/stack_kubernetes.sh)
2. Show, do not run:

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

3. [`examples/README.md`](examples/README.md#with-zenml-the-code-stays-the-same-and-only-the-stack-changes): the table of the local and the Kubernetes stack.

## 9:00-10:00 Conclusions

No commands; the conclusions are in [notes_full.md](notes_full.md#900-1000-what-i-liked-and-what-got-in-the-way).

## After the talk: delete the runs and the pipeline

1. Every run, the pipeline stays:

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

2. The pipeline with all its runs:

   ```sh
   export UV_PROJECT=seminar_zenml
   export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
   export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
   export ZENML_ANALYTICS_OPT_IN=false

   uv run zenml pipeline list
   uv run zenml pipeline delete wine_quality -y
   ```
