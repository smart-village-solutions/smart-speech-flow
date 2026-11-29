#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/production-common.sh
source "$SCRIPT_DIR/lib/production-common.sh"

load_production_endpoints
if [[ "$SSF_FRONTEND_IMAGE" == *@* ]]; then
  log_error 'Building a frontend requires a local prod-... tag in SSF_FRONTEND_IMAGE'
  exit 1
fi
case "$SSF_BRANDING_PROFILE" in
  kassel) brand=kassel ;;
  local) brand=ssf ;;
  *) log_error 'SSF_BRANDING_PROFILE must be local or kassel for production'; exit 1 ;;
esac
docker build --tag "$SSF_FRONTEND_IMAGE" \
  --build-arg "VITE_API_BASE_URL=https://$SSF_API_HOST" \
  --build-arg "VITE_WS_BASE_URL=wss://$SSF_API_HOST" \
  --build-arg "VITE_KEYCLOAK_URL=https://$SSF_AUTH_HOST" \
  --build-arg "VITE_KEYCLOAK_CLIENT_ID=${VITE_KEYCLOAK_CLIENT_ID:-ssf-frontend}" \
  --build-arg "VITE_BRAND=${VITE_BRAND:-$brand}" \
  --build-arg "VITE_APP_NAME=$SSF_DISPLAY_NAME" \
  --build-arg "SSF_BRANDING_PROFILE=$SSF_BRANDING_PROFILE" \
  --build-arg 'SSF_REQUIRE_LEGAL_LINKS=1' \
  --build-arg "SSF_CSP_MODE=${SSF_CSP_MODE:-report-only}" \
  "$SSF_PROJECT_ROOT/services/frontend"
