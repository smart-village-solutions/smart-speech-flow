"""Public ingress must preserve liveness and keep operational routes private."""

from tests.compose_documents import PRODUCTION_COMPOSE, ROOT, load_compose


def test_public_api_hosts_exclude_the_same_operational_paths() -> None:
    labels = load_compose(PRODUCTION_COMPOSE)["services"]["api_gateway"]["labels"]
    rules = dict(label.split("=", 1) for label in labels)
    production_rule = rules["traefik.http.routers.api_gateway.rule"]
    template = load_compose(PRODUCTION_COMPOSE.with_name("kassel-traefik.yml.example"))
    alias_rule = template["http"]["routers"]["kassel-api-alias"]["rule"]
    exclusions = production_rule.split(" && ", 1)[1]

    assert alias_rule.split(" && ", 1)[1] == exclusions
    assert exclusions.startswith("!(")
    for path in ("/metrics", "/docs", "/redoc", "/openapi.json", "/api/websocket/monitoring"):
        assert f"Path(`{path}`)" in exclusions
        assert f"PathPrefix(`{path}/`)" in exclusions
    assert "Path(`/health`)" not in exclusions


def test_monitoring_template_restricts_grafana_and_keeps_prometheus_internal() -> None:
    template = load_compose(PRODUCTION_COMPOSE.with_name("kassel-traefik.yml.example"))["http"]
    assert all("prometheus" not in name for name in template["routers"])
    assert all("prometheus" not in name for name in template["services"])
    (allowlist,) = template["routers"]["kassel-grafana"]["middlewares"]
    assert template["middlewares"][allowlist]["ipAllowList"]["sourceRange"] == [
        "127.0.0.1/32",
        "::1/128",
    ]

    scrape_targets = load_compose(ROOT / "monitoring/prometheus.yml")["scrape_configs"]
    assert any(
        "api_gateway:8000" in group["targets"]
        for job in scrape_targets
        for group in job.get("static_configs", [])
    )


def test_session_body_limit_applies_to_posts_on_both_hosts() -> None:
    labels = load_compose(PRODUCTION_COMPOSE)["services"]["api_gateway"]["labels"]
    settings = dict(label.split("=", 1) for label in labels)
    template = load_compose(PRODUCTION_COMPOSE.with_name("kassel-traefik.yml.example"))
    alias = template["http"]["routers"]["kassel-api-session-posts"]
    prefix = "traefik.http.routers.api_gateway_session_posts."
    method_and_paths = "Method(`POST`) && (PathPrefix(`/api/admin/session/`) || PathPrefix(`/api/customer/session/`))"

    assert settings[prefix + "rule"].endswith(" && " + method_and_paths)
    assert alias["rule"].endswith(" && " + method_and_paths)
    assert alias["priority"] == int(settings[prefix + "priority"])
    middleware = settings[prefix + "middlewares"]
    assert alias["middlewares"] == [f"{middleware}@docker"]
    assert (
        int(settings[f"traefik.http.middlewares.{middleware}.buffering.maxRequestBodyBytes"])
        == 33 * 1024**2
    )
