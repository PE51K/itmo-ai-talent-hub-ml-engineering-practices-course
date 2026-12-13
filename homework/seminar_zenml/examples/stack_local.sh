#!/usr/bin/env bash
# The local stack: the steps of seminar_zenml/pipeline.py run one after another in the Python process
# of the command, and their outputs go to a folder in the ZenML config folder on this disk.
# `zenml init` registers the same stack as `default`; here it is registered by hand to compare with
# stack_kubernetes.sh. Run from homework/ with UV_PROJECT=seminar_zenml.
set -euo pipefail

uv run zenml orchestrator register laptop --flavor=local
uv run zenml artifact-store register laptop --flavor=local
uv run zenml stack register laptop -o laptop -a laptop
uv run zenml stack set laptop
uv run python -m seminar_zenml.pipeline
