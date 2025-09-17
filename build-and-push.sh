#!/bin/bash

# Build and push multi-platform image (AMD64 + ARM64)
# Usage: 
#   ./build-and-push.sh [tag]                    # Build and push multi-platform (DEFAULT)
#   ./build-and-push.sh [tag] --no-push         # Build multi-platform locally only
#   ./build-and-push.sh [tag] --single-platform # Build current platform only (for testing)

TAG=${1:-"0.0.1"}
MODE=${2:-""}
IMAGE_NAME="sanketikahub/nlweb"
FULL_TAG="${IMAGE_NAME}:${TAG}"

# Create buildx builder if it doesn't exist (needed for multi-platform)
docker buildx create --name nlweb-builder --use 2>/dev/null || docker buildx use nlweb-builder

if [[ "$MODE" == "--single-platform" ]]; then
    echo "Building single-platform image (current arch only): ${FULL_TAG}"
    docker build -t ${FULL_TAG} .
    echo "Successfully built locally: ${FULL_TAG}"
elif [[ "$MODE" == "--no-push" ]]; then
    echo "Building multi-platform image locally (AMD64 + ARM64): ${FULL_TAG}"
    # Build for multiple platforms locally (no push) - Note: --load doesn't work with multi-platform
    docker buildx build \
      --platform linux/amd64,linux/arm64 \
      -t ${FULL_TAG} \
      .
    echo "Successfully built multi-platform image: ${FULL_TAG}"
    echo "Note: Multi-platform images are stored in buildx cache, not local Docker images"
else
    echo "Building and pushing multi-platform image (AMD64 + ARM64): ${FULL_TAG}"
    # DEFAULT: Build for multiple platforms and push
    docker buildx build \
      --platform linux/amd64,linux/arm64 \
      -t ${FULL_TAG} \
      --push \
      .
    echo "Successfully built and pushed multi-platform image: ${FULL_TAG}"
    echo "Available for: Intel/AMD (x86_64) and Apple Silicon (ARM64) systems"
fi

echo "You can now use this image in docker-compose.yaml"