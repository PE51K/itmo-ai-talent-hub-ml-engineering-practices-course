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

# laptop: the name of the new orchestrator; --flavor=local: the steps run in this command's process.
uv run zenml orchestrator register laptop --flavor=local
# laptop: the name of the new stack; -o: its orchestrator, -a: its artifact store, each by name.
# The stack takes the store default: deleting a store of its own leaves the artifacts saved in it,
# wine among them, without their files, and the next run fails with FileNotFoundError.
uv run zenml stack register laptop -o laptop -a default
# Makes laptop the active stack of homework/, so the next command runs on it.
uv run zenml stack set laptop
uv run python -m seminar_zenml.pipeline
