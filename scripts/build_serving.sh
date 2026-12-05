#!/usr/bin/env bash
# Build API and web images with OCI media types.
#
# Container Apps in this subscription runs an express/consumption environment
# that rejects images with mixed Docker/OCI layer media types. Buildx with
# oci-mediatypes=true avoids that failure.
set -euo pipefail

ACR="${AZURE_ACR_NAME:-acrhidrogkiq7v7oc3lns}"
LOGIN_SERVER="${ACR}.azurecr.io"
TAG="${1:-v1}"
API_BASE_URL="${VITE_API_BASE_URL:-}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

az acr login --name "$ACR"

docker buildx build \
  --platform linux/amd64 \
  --pull \
  --provenance=false \
  --sbom=false \
  --output "type=image,name=${LOGIN_SERVER}/api:${TAG},push=true,oci-mediatypes=true" \
  "$ROOT/serving/api"

docker buildx build \
  --platform linux/amd64 \
  --pull \
  --provenance=false \
  --sbom=false \
  --build-arg VITE_API_BASE_URL="${API_BASE_URL}" \
  --output "type=image,name=${LOGIN_SERVER}/web:${TAG},push=true,oci-mediatypes=true" \
  "$ROOT/serving/web"

echo "pushed api:${TAG} and web:${TAG}"
