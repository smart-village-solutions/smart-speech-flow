#!/bin/bash

# Use Compose's dotenv parser without evaluating the file as shell code.
grafana_backup_auth() {
    docker compose --env-file "$1" -f - config --format json <<'YAML' |
services:
  dashboard-backup:
    image: grafana/grafana
    environment:
      user: ${GRAFANA_ADMIN_USER:-admin}
      password: ${GRAFANA_ADMIN_PASSWORD:-}
YAML
        jq -r '.services["dashboard-backup"].environment
            | if .password == "" then "" else (.user + ":" + .password | @base64) end'
}

export_grafana_dashboards() (
    set +x
    set -o pipefail
    umask 077

    local env_file=$1
    local output=$2
    local url=${GRAFANA_BACKUP_URL:-http://localhost:3000}
    local auth listing uids uid dashboard
    url=${url%/}

    if [[ ! -f "$env_file" ]]; then
        return 0
    fi
    if ! command -v curl >/dev/null || ! command -v jq >/dev/null; then
        echo "Skipping Grafana dashboard export because curl or jq is missing." >&2
        return 0
    fi
    case "$url" in
        http://localhost:3000|http://127.0.0.1:3000|https://*) ;;
        *)
            echo "GRAFANA_BACKUP_URL must use HTTPS or the local Grafana port." >&2
            return 1
            ;;
    esac
    if ! curl --disable --fail --silent --max-time 10 -- "$url/api/health" >/dev/null; then
        echo "Skipping Grafana dashboard export because Grafana is unavailable." >&2
        return 0
    fi

    auth=$(grafana_backup_auth "$env_file") || return
    if [[ -z "$auth" ]]; then
        return 0
    fi

    grafana_backup_get() {
        # Read the header on stdin and bypass any user curl configuration.
        printf 'Authorization: Basic %s\n' "$auth" |
            curl --disable --fail --silent --show-error --max-time 30 --header @- -- "$url$1"
    }

    listing=$(grafana_backup_get '/api/search?type=dash-db') || return
    uids=$(jq -r 'if type != "array" then error("Expected a dashboard list")
        else .[] | .uid | if type == "string" and test("^[A-Za-z0-9_-]+$")
        then . else error("Invalid dashboard UID") end end' <<< "$listing") || return
    mkdir -p "$output"
    while IFS= read -r uid; do
        [[ -n "$uid" ]] || continue
        dashboard=$(grafana_backup_get "/api/dashboards/uid/$uid") || return
        printf '%s\n' "$dashboard" > "$output/$uid.json" || return
    done <<< "$uids"

    echo "Grafana dashboards exported"
)
