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
uv run zenml integration install kubernetes s3 aws --uv -y
# ZenML refuses to run a stack with a remote orchestrator against the server of `zenml login --local`.
uv run zenml login "$ZENML_SERVER"

# One connector takes the credentials of the AWS CLI and gives each component access to its resource.
uv run zenml service-connector register aws --type aws --auto-configure

uv run zenml orchestrator register eks --flavor=kubernetes
uv run zenml orchestrator connect eks --connector aws --resource-id "$EKS_CLUSTER"
uv run zenml artifact-store register s3 --flavor=s3 --path="$S3_BUCKET"
uv run zenml artifact-store connect s3 --connector aws --resource-id "$S3_BUCKET"
# ECR accepts a push only into an existing repository; ZenML pushes to the repository zenml.
aws ecr create-repository --repository-name zenml
uv run zenml container-registry register ecr --flavor=aws --uri="$ECR_REGISTRY"
uv run zenml container-registry connect ecr --connector aws --resource-id "$ECR_REGISTRY"

uv run zenml stack register eks -o eks -a s3 -c ecr
uv run zenml stack set eks
uv run python -m seminar_zenml.pipeline
