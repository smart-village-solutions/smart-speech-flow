#!/usr/bin/env bash

set -o pipefail

SSF_PROJECT_ROOT="${SSF_PROJECT_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
SSF_COMPOSE_FILE="${SSF_COMPOSE_FILE:-$SSF_PROJECT_ROOT/deploy/production/docker-compose.production.yml}"
SSF_PROJECT_NAME="${SSF_PROJECT_NAME:-ssf-backend}"

log_error() {
  printf '%s\n' "$*" >&2
}

production_compose() {
  docker compose \
    --project-name "$SSF_PROJECT_NAME" \
    --env-file "$SSF_PROJECT_ROOT/.env" \
    --file "$SSF_COMPOSE_FILE" \
    "$@"
}

load_production_endpoints() {
  local settings host
  settings="$(production_compose config --environment)" || return 1
  local key value seen=' '
  local host_pattern='^([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]([a-z0-9-]{0,61}[a-z0-9])?$'

  SSF_FRONTEND_HOST= SSF_API_HOST= SSF_AUTH_HOST= SSF_STUDIO_HOST=
  SSF_ACME_EMAIL= SSF_FRONTEND_IMAGE= SSF_KEYCLOAK_IMAGE=
  SSF_DISPLAY_NAME= SSF_BRANDING_PROFILE= SSF_AUTH_SMOKE_URL= SSF_LOGIN_DIRECTORY_SMOKE_URL=
  STUDIO_RUNTIME_CONFIGURATION_BASE_URL=
  while IFS='=' read -r key value; do
    case "$key" in
      SSF_FRONTEND_HOST|SSF_API_HOST|SSF_AUTH_HOST|SSF_STUDIO_HOST|SSF_ACME_EMAIL|\
      SSF_FRONTEND_IMAGE|SSF_KEYCLOAK_IMAGE|SSF_DISPLAY_NAME|SSF_BRANDING_PROFILE|\
      SSF_AUTH_SMOKE_URL|SSF_LOGIN_DIRECTORY_SMOKE_URL|STUDIO_RUNTIME_CONFIGURATION_BASE_URL)
        if [[ "$seen" == *" $key "* ]]; then
          log_error "Duplicate Compose environment setting: $key"
          return 1
        fi
        seen+="$key "
        printf -v "$key" '%s' "$value"
        ;;
    esac
  done <<<"$settings"

  for key in SSF_FRONTEND_HOST SSF_API_HOST SSF_AUTH_HOST SSF_STUDIO_HOST; do
    host="${!key}"
    if [[ ! "$host" =~ $host_pattern || "${#host}" -gt 253 || "$host" == *.localhost ]]; then
      log_error "$key must be a public DNS hostname without a scheme, port or path"
      return 1
    fi
  done
  if [[ "$SSF_FRONTEND_HOST" == "$SSF_API_HOST" || "$SSF_FRONTEND_HOST" == "$SSF_AUTH_HOST" ||
        "$SSF_API_HOST" == "$SSF_AUTH_HOST" ]]; then
    log_error 'SSF_FRONTEND_HOST, SSF_API_HOST and SSF_AUTH_HOST must use distinct hostnames'
    return 1
  fi
  if [[ ! "$SSF_ACME_EMAIL" =~ ^[^[:space:]@]+@[^[:space:]@]+\.[^[:space:]@]+$ ]]; then
    log_error 'SSF_ACME_EMAIL must be an email address'
    return 1
  fi
  for key in SSF_FRONTEND_IMAGE SSF_KEYCLOAK_IMAGE; do
    if [[ ! "${!key}" =~ ^[^[:space:]@]+(@sha256:[a-f0-9]{64}|:prod-[a-zA-Z0-9][a-zA-Z0-9._-]*)$ ]]; then
      log_error "$key must use a release tag (prod-...) or a sha256 digest"
      return 1
    fi
  done
  SSF_DISPLAY_NAME="${SSF_DISPLAY_NAME:-Smart Speech Flow}"
  SSF_BRANDING_PROFILE="${SSF_BRANDING_PROFILE:-local}"
  STUDIO_RUNTIME_CONFIGURATION_BASE_URL="${STUDIO_RUNTIME_CONFIGURATION_BASE_URL:-https://$SSF_STUDIO_HOST}"
}

is_positive_integer() {
  [[ "$1" =~ ^[1-9][0-9]*$ ]]
}
