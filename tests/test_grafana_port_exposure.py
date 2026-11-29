"""Grafana remains reachable through Traefik without a direct host port."""

from tests.compose_documents import DEVELOPMENT_COMPOSE, PRODUCTION_COMPOSE, load_compose


def test_development_grafana_is_only_reachable_through_traefik() -> None:
    service = load_compose(DEVELOPMENT_COMPOSE)["services"]["grafana"]

    assert "ports" not in service
    labels = service.get("labels", [])
    assert any("traefik.http.routers.grafana.rule=" in label for label in labels)
    assert any("traefik.http.services.grafana.loadbalancer.server.port=3000" in label for label in labels)


def test_production_grafana_is_only_routed_by_installation_config() -> None:
    services = load_compose(PRODUCTION_COMPOSE)["services"]
    grafana = services["grafana"]
    assert "ports" not in grafana
    assert "traefik.enable=true" not in grafana.get("labels", [])
    traefik = services["traefik"]
    assert "--providers.docker.exposedbydefault=false" in traefik["command"]
    assert "--providers.file.directory=/etc/traefik/dynamic" in traefik["command"]
    assert "../../traefik/dynamic:/etc/traefik/dynamic:ro" in traefik["volumes"]

    config = load_compose(PRODUCTION_COMPOSE.with_name("kassel-traefik.yml.example"))["http"]
    router = config["routers"]["kassel-grafana"]
    assert router["entryPoints"] == ["websecure"]
    assert router["tls"] == {"certResolver": "le"}
    upstream = config["services"][router["service"]]["loadBalancer"]["servers"]
    assert upstream == [{"url": "http://grafana:3000"}]
