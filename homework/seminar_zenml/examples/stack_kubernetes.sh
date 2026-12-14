#!/usr/bin/env bash
# The Kubernetes stack on AWS: each step of seminar_zenml/pipeline.py runs in its own pod of an EKS
# cluster, the outputs go to an S3 bucket, and the image with the packages of uv.lock goes to ECR.
# Needs the AWS CLI logged in to the cluster's account.
set -euo pipefail

# uv run finds the project seminar_zenml, and src.train finds params.yaml, from homework/.
cd "$(dirname "$0")/../.."
export UV_PROJECT=seminar_zenml
export ZENML_ANALYTICS_OPT_IN=false
# ZenML builds the image with the local Docker and ignores the docker context of colima.
export DOCKER_HOST="${DOCKER_HOST:-unix://$HOME/.colima/default/docker.sock}"

: "${ZENML_SERVER:?the URL of a deployed ZenML server that the pods can reach}"
: "${EKS_CLUSTER:?the name of the EKS cluster}"
: "${S3_BUCKET:?the bucket for the artifacts, as s3://name}"
: "${ECR_REGISTRY:?the ECR registry, as ACCOUNT.dkr.ecr.REGION.amazonaws.com}"

# Packages of the flavors kubernetes, s3, and aws; ZenML adds the same packages to the image.
# --uv: installs them with uv instead of pip; -y: no confirmation.
uv run zenml integration install kubernetes s3 aws --uv -y
# The argument is the URL of the server. ZenML refuses to run a stack with a remote orchestrator
# against the server of `zenml login --local`.
uv run zenml login "$ZENML_SERVER"

# One connector takes the credentials of the AWS CLI and gives each component access to its resource.
# aws: the name of the connector; --type aws: the connector type; --auto-configure: reads the
# credentials from the environment variables and the files of the AWS CLI on this machine.
uv run zenml service-connector register aws --type aws --auto-configure

# In register, the first argument is the name of the new component and --flavor its implementation:
# kubernetes runs a pod per step, s3 keeps the outputs in a bucket, aws is ECR. --path is the
# bucket of the store, --uri the address of the registry. In connect, --connector names the
# connector and --resource-id the cluster, the bucket, or the registry that the component reaches
# through it.
uv run zenml orchestrator register eks --flavor=kubernetes
uv run zenml orchestrator connect eks --connector aws --resource-id "$EKS_CLUSTER"
uv run zenml artifact-store register s3 --flavor=s3 --path="$S3_BUCKET"
uv run zenml artifact-store connect s3 --connector aws --resource-id "$S3_BUCKET"
# ECR accepts a push only into an existing repository; ZenML pushes to the repository zenml, the
# value of --repository-name.
aws ecr create-repository --repository-name zenml
uv run zenml container-registry register ecr --flavor=aws --uri="$ECR_REGISTRY"
uv run zenml container-registry connect ecr --connector aws --resource-id "$ECR_REGISTRY"

# eks: the name of the new stack; -o: its orchestrator, -a: its artifact store, -c: its container
# registry, each by name. stack set makes it the active stack of homework/.
uv run zenml stack register eks -o eks -a s3 -c ecr
uv run zenml stack set eks
uv run python -m seminar_zenml.pipeline
