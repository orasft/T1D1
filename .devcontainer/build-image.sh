#!/usr/bin/env bash
# Build and optionally push the T1D1 devcontainer image.
# Usage:
#   bash .devcontainer/build-image.sh              # build locally
#   bash .devcontainer/build-image.sh TAG --push      # build and push to GHCR
set -euo pipefail

cd "$(dirname "$0")/.."

IMAGE_NAME="ghcr.io/orasft/t1d1-devcontainer"
IMAGE_TAG="${1:-latest}"
PUSH="${2:-}"

echo "==> Building ${IMAGE_NAME}:${IMAGE_TAG}"

docker build \
    --file .devcontainer/Dockerfile \
    --tag "${IMAGE_NAME}:${IMAGE_TAG}" \
    --tag "${IMAGE_NAME}:latest" \
    .devcontainer/

if [[ "${PUSH}" == "--push" ]]; then
    echo "==> Pushing ${IMAGE_NAME}:${IMAGE_TAG}"
    docker push "${IMAGE_NAME}:${IMAGE_TAG}"
    docker push "${IMAGE_NAME}:latest"
    echo "==> Done. Image available at ${IMAGE_NAME}:${IMAGE_TAG}"
else
    echo "==> Done. To push, run: bash .devcontainer/build-image.sh ${IMAGE_TAG} --push"
fi
