#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/production-common.sh
source "$SCRIPT_DIR/lib/production-common.sh"

usage() {
  log_error "Usage: deploy-production.sh [--check|--apply]"
}

acme_router_hosts() {
  jq -r '
    .services[] | (.labels // {}) as $labels |
    $labels | to_entries[] |
    select(.key | test("^traefik[.]http[.]routers[.][^.]+[.]tls[.]certresolver$")) |
    select(.value == "le") |
    ($labels[(.key | sub("[.]tls[.]certresolver$"; ".rule"))] // "") |
    scan("Host\\(`([^`]+)`\\)")[0]
  ' | sort -u
}

validate_acme_router_hosts() {
  local hosts hostname
  hosts="$(acme_router_hosts <<<"$1")" || return 1

  while IFS= read -r hostname; do
    [[ -n "$hostname" ]] || continue
    [[ "$hostname" != localhost && "$hostname" != *.localhost ]] || {
      log_error "ACME router hostname is local-only: $hostname"
      return 1
    }
    getent ahosts "$hostname" >/dev/null || {
      log_error "ACME router hostname cannot be resolved: $hostname"
      return 1
    }
  done <<<"$hosts"
}

validate_frontend_image() {
  local labels
  labels="$(docker image inspect --format '{{json .Config.Labels}}' "$SSF_FRONTEND_IMAGE")" || {
    log_error 'SSF_FRONTEND_IMAGE must be available in the local image store'
    return 1
  }
  jq -e --arg api "https://$SSF_API_HOST" --arg ws "wss://$SSF_API_HOST" \
    --arg auth "https://$SSF_AUTH_HOST" --arg name "$SSF_DISPLAY_NAME" \
    --arg profile "$SSF_BRANDING_PROFILE" '
      .["com.smartvillage.ssf.api-origin"] == $api and
      .["com.smartvillage.ssf.websocket-origin"] == $ws and
      .["com.smartvillage.ssf.auth-origin"] == $auth and
      .["com.smartvillage.ssf.display-name"] == $name and
      .["com.smartvillage.ssf.branding-profile"] == $profile and
      .["com.smartvillage.ssf.required-legal-links"] == "1"
    ' >/dev/null <<<"$labels" || {
    log_error 'SSF_FRONTEND_IMAGE metadata does not match the installation endpoints or branding requirements'
    return 1
  }
}

validate_production_config() {
  local rendered
  load_production_endpoints || return 1
  rendered="$(production_compose config --format json)" || {
    log_error 'Production Compose configuration is invalid'
    return 1
  }

  jq -e '
    .services.api_gateway |
    .network_mode != "host" and
      all(.ports[]?; .host_ip == "127.0.0.1" or .host_ip == "::1")
  ' >/dev/null <<<"$rendered" || {
    log_error 'Gateway host ports must be unpublished or bound to loopback'
    return 1
  }

  jq -e --arg frontend "$SSF_FRONTEND_HOST" --arg api "$SSF_API_HOST" \
    --arg auth "$SSF_AUTH_HOST" --arg studio_runtime "$STUDIO_RUNTIME_CONFIGURATION_BASE_URL" \
    --arg email "$SSF_ACME_EMAIL" --arg image "$SSF_FRONTEND_IMAGE" \
    --arg name "$SSF_DISPLAY_NAME" --arg authImage "$SSF_KEYCLOAK_IMAGE" '
      def route($service; $host):
        .services[$service].labels["traefik.http.routers." + $service + ".rule"] ==
          ("Host(`" + $host + "`)");
      def operational_paths:
        ["/metrics", "/api/websocket/monitoring", "/docs", "/redoc", "/openapi.json"] |
        map("Path(`" + . + "`) || PathPrefix(`" + . + "/`)") | join(" || ");
      def api_route($host):
        .services.api_gateway.labels["traefik.http.routers.api_gateway.rule"] ==
          ("Host(`" + $host + "`) && !(" + operational_paths + ")");
      route("frontend"; $frontend) and api_route($api) and
      route("keycloak"; $auth) and
      .services.api_gateway.environment.CLIENT_BASE_URL == ("https://" + $frontend) and
      .services.api_gateway.environment.SSF_DISPLAY_NAME == $name and
      .services.api_gateway.environment.KEYCLOAK_BASE_URL == ("https://" + $auth) and
      .services.api_gateway.environment.STUDIO_RUNTIME_CONFIGURATION_BASE_URL == $studio_runtime and
      (.services.api_gateway.environment.STUDIO_RUNTIME_TOKEN_URL // "") != "" and
      (.services.api_gateway.environment.STUDIO_RUNTIME_CLIENT_SECRET // "") != "" and
      .services.keycloak.environment.KC_HOSTNAME == ("https://" + $auth) and
      .services.keycloak.image == $authImage and
      (.services.traefik.command | index("--certificatesresolvers.le.acme.email=" + $email)) != null and
      .services.frontend.image == $image
    ' >/dev/null <<<"$rendered" || {
    log_error 'Production routes, gateway settings or frontend image differ from the installation configuration'
    return 1
  }

  validate_acme_router_hosts "$rendered" && validate_frontend_image
}

case "${1:---check}" in
  --check)
    validate_production_config
    ;;
  --apply)
    validate_production_config
    production_compose up -d
    ;;
  *)
    usage
    exit 2
    ;;
esac
