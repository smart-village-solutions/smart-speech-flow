"""The log collector must not ingest the monitoring stack's own retry noise."""

from pathlib import Path

import yaml

from tests.compose_documents import DEVELOPMENT_COMPOSE, PRODUCTION_COMPOSE, load_compose

ROOT = Path(__file__).resolve().parents[1]
PROMTAIL = ROOT / "monitoring" / "promtail-config.yaml"
LOKI = ROOT / "monitoring" / "loki-config.yaml"
PROMETHEUS = ROOT / "monitoring" / "prometheus.yml"
ALERTS = ROOT / "monitoring" / "alert_rules.yml"


def test_monitoring_log_feedback_is_prevented_and_observable() -> None:
    """Loki queries and collector retries must neither recurse nor go unseen."""
    promtail = yaml.safe_load(PROMTAIL.read_text())
    pipeline_stages = promtail["scrape_configs"][0]["pipeline_stages"]

    assert {
        "match": {
            "selector": r'{container=~"(^|.*-)(loki|promtail)(-[0-9]+)?"}',
            "action": "drop",
        }
    } in pipeline_stages

    loki = yaml.safe_load(LOKI.read_text())
    assert loki["limits_config"]["query_timeout"] == "5m"
    assert "querier" not in loki

    prometheus = yaml.safe_load(PROMETHEUS.read_text())
    assert prometheus["scrape_config_files"] == ["/etc/prometheus/log-collector-scrapes.yml"]
    for compose, collector, port in (
        (DEVELOPMENT_COMPOSE, "promtail", 9080),
        (PRODUCTION_COMPOSE, "alloy", 12345),
    ):
        services = load_compose(compose)["services"]
        assert str(port) in [str(item) for item in services[collector]["expose"]]
        assert "ports" not in services[collector]
        assert any(
            mount.endswith(
                f"monitoring/prometheus-{collector}-scrapes.yml:/etc/prometheus/log-collector-scrapes.yml:ro"
            )
            for mount in services["prometheus"]["volumes"]
        )
        scrape_path = ROOT / "monitoring" / f"prometheus-{collector}-scrapes.yml"
        scrape_job = {"job_name": collector, "static_configs": [{"targets": [f"{collector}:{port}"]}]}
        assert yaml.safe_load(scrape_path.read_text()) == {"scrape_configs": [scrape_job]}

    alloy = (ROOT / "monitoring" / "alloy-config.alloy").read_text()
    assert 'regex         = "/(.*-)?(loki|promtail|alloy)(-[0-9]+)?"' in alloy
    assert 'action        = "drop"' in alloy
    assert 'target_label  = "container"' in alloy

    groups = yaml.safe_load(ALERTS.read_text())["groups"]
    rules = {
        rule["alert"]: rule
        for group in groups
        if group["name"] == "ssf-monitoring-ingestion"
        for rule in group["rules"]
    }
    assert "PromtailPushRateLimited" in rules
    assert 'status_code="429"' in rules["PromtailPushRateLimited"]["expr"]
    assert "PromtailDroppedEntries" in rules
    assert "promtail_dropped_entries_total" in rules["PromtailDroppedEntries"]["expr"]
    assert 'status_code="429"' in rules["AlloyPushRateLimited"]["expr"]
    assert "loki_write_dropped_entries_total" in rules["AlloyDroppedEntries"]["expr"]
