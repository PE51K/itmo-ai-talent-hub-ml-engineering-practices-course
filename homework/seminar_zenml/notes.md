# Talk run sheet: ZenML, a portable MLOps stack

The talk with its text is [notes_full.md](notes_full.md); the setup is in [README.md](README.md#set-up-before-the-talk). Open before the talk: `pipeline.py` in the editor, a terminal in `homework/`, and the dashboard at http://127.0.0.1:8237/projects/default/runs.

## 0:00-1:00 Two versions of the pipeline

1. [`../dvc.yaml`](../dvc.yaml)
2. [`examples/kubeflow.py`](examples/kubeflow.py)

## 1:00-3:00 Steps, pipeline, stack

1. [`pipeline.py`](pipeline.py)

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

1. Terminal:

   ```sh
   export UV_PROJECT=seminar_zenml
   export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
   export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
   export ZENML_ANALYTICS_OPT_IN=false

   uv run zenml stack describe docker
   uv run zenml stack set docker
   uv run python -m seminar_zenml.pipeline --no-cache
   ```

2. Dashboard, [Runs](http://127.0.0.1:8237/projects/default/runs): the newest run, its header with Stack `docker` and Orchestrator `local_docker`.

## 8:00-9:00 The Kubernetes stack

1. [`examples/stack_kubernetes.sh`](examples/stack_kubernetes.sh)
2. [`examples/README.md`](examples/README.md#with-zenml-the-code-stays-the-same-and-only-the-stack-changes): the table of the local and the Kubernetes stack.

## 9:00-10:00 Conclusions

No commands; the conclusions are in [notes_full.md](notes_full.md#900-1000-what-i-liked-and-what-got-in-the-way).
