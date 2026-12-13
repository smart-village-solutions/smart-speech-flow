import os
import subprocess
import json
import sqlite3
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]


def test_production_deploy_entrypoint_is_executable_and_uses_canonical_compose():
    script = ROOT / "scripts/deploy-production.sh"

    assert script.is_file()
    assert script.stat().st_mode & 0o111
    content = script.read_text()
    assert "production_compose config" in content
    assert "load_production_endpoints" in content
    assert "STUDIO_RUNTIME_TOKEN_URL" in content
    assert "STUDIO_RUNTIME_CLIENT_SECRET" in content
    assert "production_compose up -d" in content


def test_health_script_checks_public_keycloak_and_login_directory_routes():
    script = (ROOT / "scripts/production-health-check.sh").read_text()

    assert "public_auth_is_healthy()" in script
    assert "SSF_AUTH_SMOKE_URL" in script
    assert "https://$SSF_AUTH_HOST/" in script
    assert "login_directory_is_healthy()" in script
    assert "SSF_LOGIN_DIRECTORY_SMOKE_URL" in script
    assert "https://$SSF_API_HOST/api/login/tenants" in script
    assert "Keycloak public route check failed" in script
    assert "Login directory check failed" in script


def test_health_script_checks_grafana_inside_its_unpublished_container():
    script = (ROOT / "scripts/production-health-check.sh").read_text()

    assert "production_compose exec -T grafana curl --disable --fail --silent --show-error --max-time 10" in script
    assert "http://127.0.0.1:3000/api/health" in script


PRODUCTION_SERVICES = (
    "traefik asr translation tts api_gateway vllm redis clickhouse "
    "keycloak-postgres ssf-postgres keycloak frontend prometheus grafana "
    "dcgm_exporter cadvisor node_exporter loki promtail"
)


def fake_health_check_environment(tmp_path, running_services):
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    services = "\n".join(running_services.split())
    fake_docker = fake_bin / "docker"
    fake_docker.write_text(
        f"""#!/usr/bin/env bash
if [[ " $* " == *" config --environment "* ]]; then
  printf '%s\n' "$FAKE_COMPOSE_ENVIRONMENT"
elif [[ "${{1:-}}" == "ps" ]]; then
  printf '%s\\n' '{services}'
elif [[ " $* " == *" exec -T prometheus "* ]]; then
  printf 'Prometheus Server is Healthy\\n'
elif [[ " $* " == *" exec -T redis "* ]]; then
  printf 'PONG\\n'
elif [[ " $* " == *" exec -T clickhouse "* ]]; then
  printf '1\\n'
elif [[ " $* " == *" exec -T keycloak "* ]]; then
  printf 'HTTP/1.1 200 OK\\n'
else
  printf 'ok\\n'
fi
"""
    )
    fake_docker.chmod(0o755)
    for name in ("nvidia-smi", "jq"):
        binary = fake_bin / name
        binary.write_text("#!/usr/bin/env bash\ncat >/dev/null\nexit 0\n")
        binary.chmod(0o755)
    fake_curl = fake_bin / "curl"
    fake_curl.write_text(
        """#!/usr/bin/env bash
printf '%s\n' "${@: -1}" >> "$FAKE_CURL_LOG"
printf '302'
"""
    )
    fake_curl.chmod(0o755)
    return {
        "PATH": f"{fake_bin}:{os.environ['PATH']}",
        "FAKE_COMPOSE_ENVIRONMENT": compose_environment(HAVELLAND),
        "FAKE_CURL_LOG": str(tmp_path / "curl.log"),
    }


def test_health_check_accepts_the_current_production_service_set_without_archive(tmp_path):
    environment = fake_health_check_environment(tmp_path, PRODUCTION_SERVICES)

    result = run_script(
        "scripts/production-health-check.sh",
        "--timeout-seconds",
        "1",
        environment=environment,
    )

    assert result.returncode == 0
    assert "Production health check passed." in result.stdout
    probes = (tmp_path / "curl.log").read_text().splitlines()
    assert f"https://{HAVELLAND['AUTH']}/" in probes
    assert f"https://{HAVELLAND['API']}/api/login/tenants" in probes


def test_health_check_respects_an_explicit_login_directory_probe(tmp_path):
    environment = fake_health_check_environment(tmp_path, PRODUCTION_SERVICES)
    probe_url = "https://api-alias.havelland.test/api/login/tenants"
    environment["FAKE_COMPOSE_ENVIRONMENT"] += f"\nSSF_LOGIN_DIRECTORY_SMOKE_URL={probe_url}"

    result = run_script(
        "scripts/production-health-check.sh",
        "--timeout-seconds",
        "1",
        environment=environment,
    )

    assert result.returncode == 0, result.stderr
    assert probe_url in (tmp_path / "curl.log").read_text().splitlines()


def test_health_check_fails_when_the_refinement_backend_is_not_running(tmp_path):
    """The gate requires vLLM to serve production refinement."""
    without_vllm = PRODUCTION_SERVICES.replace(" vllm", " ollama")
    environment = fake_health_check_environment(tmp_path, without_vllm)

    result = run_script(
        "scripts/production-health-check.sh",
        "--timeout-seconds",
        "1",
        environment=environment,
    )

    assert result.returncode != 0
    assert "Container is not running: vllm" in result.stderr + result.stdout


def run_script(*arguments, environment=None):
    env = os.environ.copy()
    if environment:
        env.update(environment)
    return subprocess.run(
        [str(ROOT / arguments[0]), *arguments[1:]],
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )


KASSEL = {
    "FRONTEND": "dialog.kassel.de",
    "API": "api.dialog.kassel.de",
    "AUTH": "auth.dialog.kassel.de",
    "STUDIO": "studio.dialog.kassel.de",
}
HAVELLAND = {
    "FRONTEND": "dialog.havelland.test",
    "API": "api.dialog.havelland.test",
    "AUTH": "auth.dialog.havelland.test",
    "STUDIO": "studio.dialog.havelland.test",
}
FRONTEND_IMAGE = "ssf-backend-frontend:prod-test"
KEYCLOAK_IMAGE = "ssf-keycloak:prod-test"
DISPLAY_NAME = "Smart Speech Flow"
ACME_EMAIL = "operator@example.test"


def compose_environment(hosts):
    return "\n".join(
        [f"SSF_{service}_HOST={host}" for service, host in hosts.items()]
        + [
            f"SSF_FRONTEND_IMAGE={FRONTEND_IMAGE}",
            f"SSF_KEYCLOAK_IMAGE={KEYCLOAK_IMAGE}",
            f"SSF_DISPLAY_NAME={DISPLAY_NAME}",
            f"SSF_ACME_EMAIL={ACME_EMAIL}",
        ]
    )


def rendered_compose(hosts, candidate_host):
    def labels(router, host):
        return {
            f"traefik.http.routers.{router}.rule": f"Host(`{host}`)",
            f"traefik.http.routers.{router}.tls.certresolver": "le",
        }

    api_labels = labels("api_gateway", hosts["API"])
    operation_paths = ("/metrics", "/api/websocket/monitoring", "/docs", "/redoc", "/openapi.json")
    excluded = " || ".join(f"Path(`{path}`) || PathPrefix(`{path}/`)" for path in operation_paths)
    api_labels["traefik.http.routers.api_gateway.rule"] += f" && !({excluded})"

    return json.dumps({
        "services": {
            "traefik": {"command": [f"--certificatesresolvers.le.acme.email={ACME_EMAIL}"]},
            "frontend": {
                "image": FRONTEND_IMAGE,
                "labels": labels("frontend", hosts["FRONTEND"]),
            },
            "api_gateway": {
                "environment": {
                    "CLIENT_BASE_URL": f"https://{hosts['FRONTEND']}",
                    "SSF_DISPLAY_NAME": DISPLAY_NAME,
                    "KEYCLOAK_BASE_URL": f"https://{hosts['AUTH']}",
                    "STUDIO_RUNTIME_CONFIGURATION_BASE_URL": f"https://{hosts['STUDIO']}",
                    "STUDIO_RUNTIME_TOKEN_URL": f"https://{hosts['AUTH']}/token",
                    "STUDIO_RUNTIME_CLIENT_SECRET": "test-secret",
                },
                "labels": api_labels,
            },
            "keycloak": {
                "image": KEYCLOAK_IMAGE,
                "environment": {"KC_HOSTNAME": f"https://{hosts['AUTH']}"},
                "labels": labels("keycloak", hosts["AUTH"]) | labels("candidate", candidate_host),
            },
        }
    })


def fake_deploy_environment(tmp_path, hosts, candidate_host=None, unresolvable_hostname=None):
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    docker_log = tmp_path / "docker.log"
    fake_docker = fake_bin / "docker"
    fake_docker.write_text(
        """#!/usr/bin/env bash
set -euo pipefail
if [[ " $* " == *" config --environment "* ]]; then
  printf '%s\n' "$FAKE_COMPOSE_ENVIRONMENT"
elif [[ " $* " == *" config --format json "* ]]; then
  printf '%s\n' "$FAKE_RENDERED_COMPOSE"
elif [[ " $* " == *" up -d "* ]]; then
  printf 'up\n' >> "$FAKE_DOCKER_LOG"
elif [[ " $* " == *" image inspect "* ]]; then
  printf '%s\n' "$FAKE_FRONTEND_LABELS"
elif [[ " $* " == *" build "* ]]; then
  printf '%s\n' "$@" >> "$FAKE_DOCKER_LOG"
fi
"""
    )
    fake_docker.chmod(0o755)
    fake_getent = fake_bin / "getent"
    fake_getent.write_text(
        """#!/usr/bin/env bash
if [[ "${2:-}" == "${FAKE_UNRESOLVABLE_HOST:-}" ]]; then
  exit 2
fi
"""
    )
    fake_getent.chmod(0o755)
    return {
        "PATH": f"{fake_bin}:{os.environ['PATH']}",
        "FAKE_DOCKER_LOG": str(docker_log),
        "FAKE_UNRESOLVABLE_HOST": unresolvable_hostname or "",
        "FAKE_COMPOSE_ENVIRONMENT": compose_environment(hosts),
        "FAKE_RENDERED_COMPOSE": rendered_compose(hosts, candidate_host or hosts["AUTH"]),
        "FAKE_FRONTEND_LABELS": json.dumps({
            "com.smartvillage.ssf.api-origin": f"https://{hosts['API']}",
            "com.smartvillage.ssf.websocket-origin": f"wss://{hosts['API']}",
            "com.smartvillage.ssf.auth-origin": f"https://{hosts['AUTH']}",
            "com.smartvillage.ssf.display-name": DISPLAY_NAME,
            "com.smartvillage.ssf.branding-profile": "local",
            "com.smartvillage.ssf.required-legal-links": "1",
        }),
    }


def test_deploy_check_rejects_a_local_acme_router_before_compose_up(tmp_path):
    environment = fake_deploy_environment(tmp_path, KASSEL, candidate_host="auth.localhost")

    result = run_script("scripts/deploy-production.sh", "--apply", environment=environment)

    assert result.returncode == 1
    assert "auth.localhost" in result.stderr
    assert not (tmp_path / "docker.log").exists()


def test_deploy_check_rejects_an_unresolvable_acme_router_before_compose_up(tmp_path):
    environment = fake_deploy_environment(
        tmp_path, KASSEL, candidate_host="missing.example.invalid",
        unresolvable_hostname="missing.example.invalid",
    )

    result = run_script("scripts/deploy-production.sh", "--apply", environment=environment)

    assert result.returncode == 1
    assert "missing.example.invalid" in result.stderr
    assert not (tmp_path / "docker.log").exists()


@pytest.mark.parametrize("hosts", [KASSEL, HAVELLAND], ids=["kassel", "havelland"])
def test_deploy_check_accepts_the_configured_routes_and_frontend_image(tmp_path, hosts):
    environment = fake_deploy_environment(tmp_path, hosts)

    result = run_script("scripts/deploy-production.sh", "--apply", environment=environment)

    assert result.returncode == 0, result.stderr
    assert (tmp_path / "docker.log").read_text() == "up\n"


@pytest.mark.parametrize("address", ["127.0.0.1", "::1"])
def test_deploy_check_accepts_a_loopback_gateway_port(tmp_path, address):
    environment = fake_deploy_environment(tmp_path, KASSEL)
    rendered = json.loads(environment["FAKE_RENDERED_COMPOSE"])
    rendered["services"]["api_gateway"]["ports"] = [
        {"host_ip": address, "target": 8000, "published": "8000"}
    ]
    environment["FAKE_RENDERED_COMPOSE"] = json.dumps(rendered)

    result = run_script("scripts/deploy-production.sh", "--apply", environment=environment)

    assert result.returncode == 0, result.stderr
    assert (tmp_path / "docker.log").read_text() == "up\n"


@pytest.mark.parametrize(
    "gateway_config",
    [
        {"ports": [{"target": 8000, "published": "8000"}]},
        {"ports": [{"host_ip": "0.0.0.0", "target": 8000, "published": "8000"}]},
        {"ports": [{"host_ip": "::", "target": 8000, "published": "8000"}]},
        {"network_mode": "host"},
    ],
    ids=["implicit-address", "public-ipv4", "public-ipv6", "host-network"],
)
def test_deploy_check_rejects_direct_gateway_exposure(tmp_path, gateway_config):
    environment = fake_deploy_environment(tmp_path, KASSEL)
    rendered = json.loads(environment["FAKE_RENDERED_COMPOSE"])
    rendered["services"]["api_gateway"].update(gateway_config)
    environment["FAKE_RENDERED_COMPOSE"] = json.dumps(rendered)

    result = run_script("scripts/deploy-production.sh", "--apply", environment=environment)

    assert result.returncode == 1
    assert "Gateway host ports must be unpublished or bound to loopback" in result.stderr
    assert not (tmp_path / "docker.log").exists()


def test_deploy_check_rejects_an_api_route_with_public_monitoring(tmp_path):
    environment = fake_deploy_environment(tmp_path, KASSEL)
    rendered = json.loads(environment["FAKE_RENDERED_COMPOSE"])
    rendered["services"]["api_gateway"]["labels"]["traefik.http.routers.api_gateway.rule"] = (
        f"Host(`{KASSEL['API']}`)"
    )
    environment["FAKE_RENDERED_COMPOSE"] = json.dumps(rendered)

    result = run_script("scripts/deploy-production.sh", "--apply", environment=environment)

    assert result.returncode == 1
    assert not (tmp_path / "docker.log").exists()


def test_deploy_check_accepts_a_private_studio_runtime_origin(tmp_path):
    environment = fake_deploy_environment(tmp_path, HAVELLAND)
    origin = "http://studio-app:3000"
    environment["FAKE_COMPOSE_ENVIRONMENT"] += f"\nSTUDIO_RUNTIME_CONFIGURATION_BASE_URL={origin}"
    rendered = json.loads(environment["FAKE_RENDERED_COMPOSE"])
    rendered["services"]["api_gateway"]["environment"]["STUDIO_RUNTIME_CONFIGURATION_BASE_URL"] = origin
    environment["FAKE_RENDERED_COMPOSE"] = json.dumps(rendered)

    result = run_script("scripts/deploy-production.sh", "--check", environment=environment)

    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("invalid_host", ["", "https://auth.havelland.test/path"])
def test_deploy_check_rejects_missing_or_invalid_installation_hosts(tmp_path, invalid_host):
    environment = fake_deploy_environment(tmp_path, HAVELLAND | {"AUTH": invalid_host})

    result = run_script("scripts/deploy-production.sh", "--apply", environment=environment)

    assert result.returncode == 1
    assert "SSF_AUTH_HOST" in result.stderr
    assert not (tmp_path / "docker.log").exists()


def test_deploy_check_rejects_colliding_public_routes(tmp_path):
    environment = fake_deploy_environment(tmp_path, HAVELLAND | {"API": HAVELLAND["AUTH"]})

    result = run_script("scripts/deploy-production.sh", "--apply", environment=environment)

    assert result.returncode == 1
    assert "must use distinct hostnames" in result.stderr
    assert not (tmp_path / "docker.log").exists()


@pytest.mark.parametrize("metadata", ["null", '{"com.smartvillage.ssf.api-origin": "https://api.dialog.kassel.de"}'])
def test_deploy_check_rejects_missing_or_wrong_frontend_metadata(tmp_path, metadata):
    environment = fake_deploy_environment(tmp_path, HAVELLAND)
    environment["FAKE_FRONTEND_LABELS"] = metadata

    result = run_script("scripts/deploy-production.sh", "--apply", environment=environment)

    assert result.returncode == 1
    assert "metadata does not match" in result.stderr
    assert not (tmp_path / "docker.log").exists()


def test_frontend_build_uses_the_installation_origins(tmp_path):
    environment = fake_deploy_environment(tmp_path, HAVELLAND)

    result = run_script("scripts/build-production-frontend.sh", environment=environment)

    assert result.returncode == 0, result.stderr
    arguments = (tmp_path / "docker.log").read_text().splitlines()
    assert FRONTEND_IMAGE in arguments
    assert f"VITE_API_BASE_URL=https://{HAVELLAND['API']}" in arguments
    assert f"VITE_WS_BASE_URL=wss://{HAVELLAND['API']}" in arguments
    assert f"VITE_KEYCLOAK_URL=https://{HAVELLAND['AUTH']}" in arguments
    assert f"VITE_APP_NAME={DISPLAY_NAME}" in arguments
    assert "SSF_BRANDING_PROFILE=local" in arguments
    assert "SSF_REQUIRE_LEGAL_LINKS=1" in arguments


def test_health_script_rejects_invalid_timeout():
    result = run_script(
        "scripts/production-health-check.sh", "--timeout-seconds", "zero"
    )
    assert result.returncode == 2
    assert "positive integer" in result.stderr


def test_health_script_reports_missing_gpu(tmp_path):
    environment = fake_health_check_environment(tmp_path, PRODUCTION_SERVICES)
    fake_nvidia_smi = tmp_path / "bin" / "nvidia-smi"
    fake_nvidia_smi.write_text("#!/usr/bin/env bash\necho 'driver unavailable' >&2\nexit 1\n")
    fake_nvidia_smi.chmod(0o755)

    result = run_script(
        "scripts/production-health-check.sh",
        "--timeout-seconds",
        "1",
        environment=environment,
    )

    assert result.returncode == 1
    assert "GPU" in result.stderr


def test_backup_verifier_rejects_missing_required_artifact(tmp_path):
    backup = tmp_path / "backup"
    backup.mkdir()
    (backup / "manifest.json").write_text('{"required": ["postgres.sql.gz"]}')

    result = run_script("scripts/verify-production-backup.sh", str(backup))

    assert result.returncode == 1
    assert "postgres.sql.gz" in result.stderr


def test_backup_verifier_rejects_latest_symlink(tmp_path):
    backup = tmp_path / "20260830_000000"
    backup.mkdir()
    latest = tmp_path / "latest"
    latest.symlink_to(backup, target_is_directory=True)

    result = run_script("scripts/verify-production-backup.sh", str(latest))

    assert result.returncode == 2
    assert "concrete backup directory" in result.stderr


def test_backup_verifier_rejects_empty_required_artifact(tmp_path):
    backup = tmp_path / "backup"
    backup.mkdir()
    (backup / "redis.rdb").touch()
    (backup / "manifest.json").write_text('{"required": ["redis.rdb"]}')

    result = run_script("scripts/verify-production-backup.sh", str(backup))

    assert result.returncode == 1
    assert "empty" in result.stderr


def test_clickhouse_backup_uses_the_configured_allowed_backup_path():
    script = (ROOT / "scripts/backup-production.sh").read_text()

    assert 'clickhouse_backup_filename="ssf-clickhouse-${timestamp}.zip"' in script
    assert "File('${clickhouse_backup_filename}')" in script
    assert "/var/lib/clickhouse/backups/${clickhouse_backup_filename}" in script
    assert 'rm -f "/var/lib/clickhouse/backups/${clickhouse_backup_filename}"' in script
    assert "/tmp/ssf-clickhouse-backup.zip" not in script


def _prepare_backup_fixture(tmp_path):
    """Build the fake docker and git binaries and a project root to back up.

    FAKE_RUNNING_SERVICES drives `compose ps`, because which services are
    running is now something the backup script asks about rather than
    something it assumes.
    """
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    docker_log = tmp_path / "docker.log"
    fake_docker = fake_bin / "docker"
    fake_docker.write_text(
        """#!/usr/bin/env bash
set -euo pipefail
printf '%s\\n' "$*" >> "$FAKE_DOCKER_LOG"
arguments="$*"
if [[ "${1:-}" == "volume" && "${2:-}" == "inspect" ]]; then
  # The feedback store's volume is the deployed-ever marker; absent means the
  # runbook has never been run here. Every other volume still resolves, or the
  # archiving step below would stop looking for them.
  if [[ "${3:-}" == *ssf-postgres-data ]] && [[ "${FAKE_FEEDBACK_VOLUME-yes}" != "yes" ]]; then
    exit 1
  fi
  printf '[]\\n'
elif [[ "$arguments" == *"exec -T ssf-postgres"* ]]; then
  if [[ " ${FAKE_RUNNING_SERVICES-ssf-postgres} " != *" ssf-postgres "* ]]; then
    printf 'service "ssf-postgres" is not running\\n' >&2
    exit 1
  fi
  printf 'feedback dump\\n'
elif [[ "$arguments" == *"exec -T keycloak-postgres"* ]]; then
  printf 'postgres dump\\n'
elif [[ "$arguments" == *"exec -T redis cat /tmp/ssf-backup.rdb"* ]]; then
  printf 'redis dump\\n'
elif [[ "$arguments" == *"exec -T clickhouse cat /var/lib/clickhouse/backups/"* ]]; then
  printf 'clickhouse dump\\n'
elif [[ "${1:-}" == "run" ]]; then
  backup_mount=''
  for argument in "$@"; do
    if [[ "$argument" == *":/backup" ]]; then
      backup_mount="${argument%:/backup}"
    fi
  done
  archive="${arguments##*/backup/volumes/}"
  archive="${archive%% *}"
  mkdir -p "$backup_mount/volumes"
  /usr/bin/tar -C /tmp -czf "$backup_mount/volumes/$archive" --files-from /dev/null
fi
"""
    )
    fake_docker.chmod(0o755)
    fake_git = fake_bin / "git"
    fake_git.write_text("#!/usr/bin/env bash\nprintf 'test-revision\\n'\n")
    fake_git.chmod(0o755)

    project_root = tmp_path / "project"
    for directory in ("deploy/production", "monitoring", "letsencrypt", "models"):
        (project_root / directory).mkdir(parents=True, exist_ok=True)
    (project_root / "traefik/dynamic").mkdir(parents=True)
    (project_root / "traefik/dynamic/tenant.yml").write_text("http: {}\n")
    (project_root / "monitoring/loki-data").mkdir()
    (project_root / "monitoring/promtail-data").mkdir()
    (project_root / "monitoring/loki-data/live.log").write_text("live log data\n")
    (project_root / "monitoring/promtail-data/positions.yaml").write_text("positions\n")
    (project_root / "monitoring/prometheus.yml").write_text("global: {}\n")
    grafana_database = project_root / "monitoring/grafana/grafana.db"
    grafana_database.parent.mkdir()
    source_connection = sqlite3.connect(grafana_database)
    source_connection.execute("PRAGMA journal_mode=WAL")
    source_connection.execute("CREATE TABLE backup_check (value TEXT)")
    source_connection.execute("INSERT INTO backup_check VALUES ('consistent snapshot')")
    source_connection.commit()
    assert grafana_database.with_name("grafana.db-wal").exists()
    (project_root / ".env").write_text("CLICKHOUSE_DB=ssf\n")

    backup_root = tmp_path / "backups"
    environment = {
        "PATH": f"{fake_bin}:{os.environ['PATH']}",
        "FAKE_DOCKER_LOG": str(docker_log),
        "SSF_BACKUP_ROOT": str(backup_root),
        "SSF_CLICKHOUSE_DATABASE": "ssf",
        "SSF_PROJECT_ROOT": str(project_root),
    }

    return (
        environment,
        backup_root,
        docker_log,
        grafana_database,
        source_connection,
    )


def test_backup_captures_persistent_production_state(tmp_path):
    environment, backup_root, docker_log, grafana_database, source_connection = (
        _prepare_backup_fixture(tmp_path)
    )
    try:
        result = run_script("scripts/backup-production.sh", environment=environment)
    finally:
        source_connection.close()

    assert result.returncode == 0, result.stderr
    backup = next(path for path in backup_root.iterdir() if path.is_dir())
    manifest = json.loads((backup / "manifest.json").read_text())
    assert "grafana.db" in manifest["required"]
    assert "ollama-models.txt" not in manifest["required"]
    # The authoritative feedback store: retained for twelve months, and until
    # this line it was the one stateful service with no recovery path.
    assert "ssf-postgres.sql.gz" in manifest["required"]
    # Conversations are transient outside a recording (spec §16): neither Redis
    # nor the live delivery audio is backed up.
    assert "redis.rdb" not in manifest["required"]
    assert not (backup / "redis.rdb").exists()
    assert not any("audio" in item for item in manifest["required"])
    assert "volumes/ssf-backend_ollama-data.tar.gz" not in manifest["required"]
    assert not (backup / "ollama-models.txt").exists()
    docker_calls = docker_log.read_text()
    for volume in (
        "ssf-backend_ollama-data",
        "ssf-backend_clickhouse-data",
        "ssf-backend_keycloak-postgres-data",
        "ssf-backend_redis-data",
        "ssf-backend_audio-data",
        "1980baddd3a6bd8bcade314d6f81d3716e73ae9bba6655b90d4179ff7b1990a7",
    ):
        assert volume not in manifest["required"]
        assert volume not in docker_calls
    assert "exec -T redis" not in docker_calls
    assert "exec -T ollama" not in docker_calls
    with sqlite3.connect(backup / "grafana.db") as connection:
        assert connection.execute("SELECT value FROM backup_check").fetchone() == (
            "consistent snapshot",
        )
    configuration_listing = subprocess.run(
        ["tar", "-tzf", backup / "configuration.tar.gz"],
        text=True,
        capture_output=True,
        check=True,
    ).stdout
    assert "monitoring/prometheus.yml" in configuration_listing
    assert "traefik/dynamic/tenant.yml" in configuration_listing
    assert "monitoring/loki-data/live.log" not in configuration_listing
    assert "monitoring/promtail-data/positions.yaml" not in configuration_listing
    assert "monitoring/grafana/grafana.db" not in configuration_listing

    grafana_database.unlink()
    grafana_database.with_name("grafana.db-wal").unlink(missing_ok=True)
    grafana_database.with_name("grafana.db-shm").unlink(missing_ok=True)
    missing_database_root = tmp_path / "missing-database-backups"
    missing_database_result = run_script(
        "scripts/backup-production.sh",
        environment={**environment, "SSF_BACKUP_ROOT": str(missing_database_root)},
    )
    assert missing_database_result.returncode == 1


def test_tenant_cutover_wrapper_refuses_a_running_gateway(tmp_path):
    fake_docker = tmp_path / "docker"
    fake_docker.write_text(
        "#!/usr/bin/env bash\n"
        "if [[ \"$*\" == *\"ps --status running --services\"* ]]; then\n"
        "  printf 'api_gateway\\nredis\\n'\n"
        "fi\n"
    )
    fake_docker.chmod(0o755)

    result = run_script(
        "scripts/reset-legacy-conversation-state.sh",
        "--destructive-reset-production",
        environment={"PATH": f"{tmp_path}:{os.environ['PATH']}"},
    )

    assert result.returncode == 1
    assert "api_gateway is still running" in result.stderr


def test_tenant_cutover_wrapper_runs_only_the_guarded_one_off_command(tmp_path):
    docker_log = tmp_path / "docker.log"
    fake_docker = tmp_path / "docker"
    fake_docker.write_text(
        "#!/usr/bin/env bash\n"
        "printf '%s\\n' \"$*\" >> \"$FAKE_DOCKER_LOG\"\n"
        "exit 0\n"
    )
    fake_docker.chmod(0o755)

    result = run_script(
        "scripts/reset-legacy-conversation-state.sh",
        "--destructive-reset-production",
        environment={
            "PATH": f"{tmp_path}:{os.environ['PATH']}",
            "FAKE_DOCKER_LOG": str(docker_log),
        },
    )

    assert result.returncode == 0, result.stderr
    calls = docker_log.read_text()
    assert "ps --status running --services" in calls
    assert (
        "run --rm --no-deps api_gateway python -m services.api_gateway.tenant_cutover "
        "--apply --confirm-empty-production"
    ) in calls


def test_tenant_cutover_wrapper_exposes_a_non_destructive_preview(tmp_path):
    docker_log = tmp_path / "docker.log"
    fake_docker = tmp_path / "docker"
    fake_docker.write_text(
        "#!/usr/bin/env bash\n"
        "printf '%s\\n' \"$*\" >> \"$FAKE_DOCKER_LOG\"\n"
        "exit 0\n"
    )
    fake_docker.chmod(0o755)

    result = run_script(
        "scripts/reset-legacy-conversation-state.sh",
        "--dry-run",
        environment={
            "PATH": f"{tmp_path}:{os.environ['PATH']}",
            "FAKE_DOCKER_LOG": str(docker_log),
        },
    )

    assert result.returncode == 0, result.stderr
    calls = docker_log.read_text()
    assert (
        "run --rm --no-deps api_gateway python -m services.api_gateway.tenant_cutover "
        "--dry-run"
    ) in calls
    assert "--apply" not in calls


def test_backup_survives_a_host_without_the_feedback_database(tmp_path):
    """A host that has not run the feedback runbook still gets a backup.

    Every other stateful service predates the feedback store, and all six of
    its variables are required, so the first host to receive this compose file
    has no `ssf-postgres` at all. Aborting there would silently stop backing up
    Keycloak, Redis and ClickHouse -- the failure mode that matters, because
    nothing would notice until a restore.
    """
    environment, backup_root, _, _, source_connection = _prepare_backup_fixture(tmp_path)
    environment["FAKE_FEEDBACK_VOLUME"] = "no"

    try:
        result = run_script("scripts/backup-production.sh", environment=environment)
    finally:
        source_connection.close()

    assert result.returncode == 0, result.stderr
    assert "has never been deployed" in result.stderr

    backup = next(path for path in backup_root.iterdir() if path.is_dir())
    manifest = json.loads((backup / "manifest.json").read_text())
    assert "ssf-postgres.sql.gz" not in manifest["required"]
    assert "keycloak-postgres.sql.gz" in manifest["required"]
    assert "clickhouse-native-backup.zip" in manifest["required"]


def test_backup_fails_rather_than_skipping_a_deployed_feedback_database(tmp_path):
    """A stopped container and a host that never deployed the store look the
    same to `compose ps`, and they are not the same thing.

    The first has up to twelve months of feedback to lose. Skipping it would
    drop ssf-postgres.sql.gz from `required`, so verify-production-backup.sh
    would pass and the backup would report complete with the one irreplaceable
    database missing -- the failure nobody notices until a restore.
    """
    environment, backup_root, _, _, source_connection = _prepare_backup_fixture(tmp_path)
    environment["FAKE_FEEDBACK_VOLUME"] = "yes"
    environment["FAKE_RUNNING_SERVICES"] = "keycloak-postgres redis clickhouse ollama"

    try:
        result = run_script("scripts/backup-production.sh", environment=environment)
    finally:
        source_connection.close()

    assert result.returncode != 0, result.stdout
    assert not list(backup_root.iterdir()) or all(
        path.name.startswith(".staging-") for path in backup_root.iterdir()
    )
