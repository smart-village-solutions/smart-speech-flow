"""Public liveness reuses the background probes without opening connections."""

from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from services.api_gateway.app import app


def test_health_reads_the_cached_status_without_probing_services(gateway_dependencies, monkeypatch):
    monitor = gateway_dependencies.service_health
    probe = AsyncMock(side_effect=AssertionError("Liveness must not call a speech service"))
    monkeypatch.setattr(monitor, "_perform_health_request", probe)
    monitor.service_status["asr"].is_healthy = True
    monitor.service_status["translation"].status_code = 503
    monitor.service_status["tts"].error_message = "speech-internal:8000"

    response = TestClient(app).get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "services": {"ASR": "ok", "Translation": "Fehler (503)", "TTS": "nicht erreichbar"}
    }
    probe.assert_not_awaited()
