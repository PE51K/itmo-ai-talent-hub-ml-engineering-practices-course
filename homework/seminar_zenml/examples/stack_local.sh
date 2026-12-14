#!/usr/bin/env bash
# The local stack: the steps of seminar_zenml/pipeline.py run one after another in the Python process
# of the command, and their outputs go to a folder in the ZenML config folder on this disk.
# `zenml init` registers the same stack as `default`; here it is registered by hand to compare with
# stack_kubernetes.sh.
set -euo pipefail

# uv run finds the project seminar_zenml, and src.train finds params.yaml, from homework/.
cd "$(dirname "$0")/../.."
export UV_PROJECT=seminar_zenml
export ZENML_ANALYTICS_OPT_IN=false

uv run zenml orchestrator register laptop --flavor=local
# The stack takes the store default: deleting a store of its own leaves the artifacts saved in it,
# wine among them, without their files, and the next run fails with FileNotFoundError.
uv run zenml stack register laptop -o laptop -a default
uv run zenml stack set laptop
uv run python -m seminar_zenml.pipeline
