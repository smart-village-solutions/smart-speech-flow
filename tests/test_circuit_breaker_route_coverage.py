from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import FastAPI
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from services.api_gateway.auth import require_ssf_privileged_user
from services.api_gateway.circuit_breaker_client import CircuitBreakerServiceClient
from services.api_gateway.dependencies import get_circuit_breaker_client
from services.api_gateway.routes import circuit_breaker
from services.api_gateway.service_health import ServiceHealthManager
from services.api_gateway.unhandled_errors import UnhandledErrorMiddleware


def test_every_circuit_breaker_route_is_an_explicit_read_or_requires_privileged_access():
    public_reads = {
        "/health/services",
        "/health/services/{service_name}",
        "/health/circuit-breakers",
        "/health/degradation",
        "/health/summary",
    }
    for route in circuit_breaker.router.routes:
        assert isinstance(route, APIRoute)
        if route.methods == {"GET"} and route.path in public_reads:
            continue
        assert any(
            dependency.call is require_ssf_privileged_user
            for dependency in route.dependant.dependencies
        ), f"{route.methods} {route.path} must have an explicit access policy"


@pytest.fixture
def circuit_breaker_client():
    return CircuitBreakerServiceClient(ServiceHealthManager())


@pytest.fixture
def client(circuit_breaker_client):
    app = FastAPI()
    # The gateway's net, as create_app installs it: these routes no longer catch.
    app.add_middleware(UnhandledErrorMiddleware)
    app.include_router(circuit_breaker.router, prefix="/api")
    app.dependency_overrides[get_circuit_breaker_client] = lambda: circuit_breaker_client
    app.dependency_overrides[require_ssf_privileged_user] = lambda: {}
    return TestClient(app, raise_server_exceptions=False)


def _circuit(state="closed", health_status=None):
    circuit = MagicMock()
    circuit.state = SimpleNamespace(value=state)
    circuit.get_health_status.return_value = health_status or {"state": state}
    return circuit


def test_services_health_returns_monitoring_timestamp(client, circuit_breaker_client, monkeypatch):
    health_status = {
        "monitoring_info": {"last_check": "2026-07-20T10:00:00Z"},
        "overall_healthy": True,
    }
    monkeypatch.setattr(
        circuit_breaker_client,
        "get_health_status",
        AsyncMock(return_value=health_status),
    )

    response = client.get("/api/health/services")

    assert response.status_code == 200
    assert response.json() == {
        "status": "success",
        "data": health_status,
        "timestamp": "2026-07-20T10:00:00Z",
    }


def test_services_health_converts_client_failure_to_server_error(
    client, circuit_breaker_client, monkeypatch
):
    monkeypatch.setattr(
        circuit_breaker_client,
        "get_health_status",
        AsyncMock(side_effect=RuntimeError("upstream unavailable")),
    )

    response = client.get("/api/health/services")

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}
    assert "upstream unavailable" not in response.text


def test_single_service_health_validates_name_and_handles_missing_service(
    client, circuit_breaker_client, monkeypatch
):
    invalid_response = client.get("/api/health/services/unknown")
    assert invalid_response.status_code == 400
    assert "Valid services: asr, translation, tts" in invalid_response.json()["detail"]

    monkeypatch.setattr(
        circuit_breaker_client,
        "get_service_status",
        AsyncMock(return_value=None),
    )
    missing_response = client.get("/api/health/services/asr")

    assert missing_response.status_code == 404
    assert missing_response.json()["detail"] == "Service 'asr' not found or not registered"


def test_single_service_health_returns_status_and_wraps_client_error(
    client, circuit_breaker_client, monkeypatch
):
    monkeypatch.setattr(
        circuit_breaker_client,
        "get_service_status",
        AsyncMock(return_value={"healthy": True}),
    )

    success_response = client.get("/api/health/services/tts")

    assert success_response.status_code == 200
    assert success_response.json()["data"] == {"healthy": True}

    monkeypatch.setattr(
        circuit_breaker_client,
        "get_service_status",
        AsyncMock(side_effect=RuntimeError("monitor failed")),
    )
    error_response = client.get("/api/health/services/tts")

    assert error_response.status_code == 500
    assert error_response.json() == {"detail": "Internal server error"}
    assert "monitor failed" not in error_response.text


def test_circuit_breaker_status_lists_each_circuit_and_handles_factory_error(
    client, circuit_breaker_client, monkeypatch
):
    circuits = {"asr": _circuit("open"), "tts": _circuit("closed")}
    monkeypatch.setattr(circuit_breaker_client, "circuit_breakers", lambda: circuits)

    success_response = client.get("/api/health/circuit-breakers")

    assert success_response.status_code == 200
    assert success_response.json()["total_circuits"] == 2
    assert success_response.json()["circuits"] == {
        "asr": {"state": "open"},
        "tts": {"state": "closed"},
    }

    monkeypatch.setattr(
        circuit_breaker_client,
        "circuit_breakers",
        MagicMock(side_effect=RuntimeError("registry failed")),
    )
    error_response = client.get("/api/health/circuit-breakers")

    assert error_response.status_code == 500
    assert error_response.json() == {"detail": "Internal server error"}
    assert "registry failed" not in error_response.text


def test_degradation_status_returns_client_data_and_wraps_errors(
    client, circuit_breaker_client, monkeypatch
):
    monkeypatch.setattr(
        circuit_breaker_client,
        "get_degradation_status",
        AsyncMock(return_value={"current_mode": "degraded"}),
    )

    success_response = client.get("/api/health/degradation")
    assert success_response.status_code == 200
    assert success_response.json()["data"] == {"current_mode": "degraded"}

    monkeypatch.setattr(
        circuit_breaker_client,
        "get_degradation_status",
        AsyncMock(side_effect=RuntimeError("degradation unavailable")),
    )
    error_response = client.get("/api/health/degradation")

    assert error_response.status_code == 500
    assert error_response.json() == {"detail": "Internal server error"}
    assert "degradation unavailable" not in error_response.text


def test_reset_one_circuit_validates_service_and_returns_state_transition(
    client, circuit_breaker_client, monkeypatch
):
    invalid_response = client.post("/api/admin/circuit-breakers/invalid/reset")
    assert invalid_response.status_code == 400

    asr_circuit = _circuit("open")
    monkeypatch.setattr(
        circuit_breaker_client,
        "circuit_breakers",
        lambda: {"asr": asr_circuit},
    )
    success_response = client.post("/api/admin/circuit-breakers/asr/reset")

    assert success_response.status_code == 200
    assert success_response.json()["old_state"] == "open"
    assert success_response.json()["new_state"] == "closed"
    asr_circuit.reset.assert_called_once_with()

    missing_response = client.post("/api/admin/circuit-breakers/tts/reset")
    assert missing_response.status_code == 404


def test_reset_all_circuits_and_wraps_reset_failure(client, circuit_breaker_client, monkeypatch):
    circuits = {"asr": _circuit("open"), "translation": _circuit("half_open")}
    monkeypatch.setattr(circuit_breaker_client, "circuit_breakers", lambda: circuits)

    success_response = client.post("/api/admin/circuit-breakers/reset-all")

    assert success_response.status_code == 200
    assert success_response.json()["results"] == {
        "asr": {"old_state": "open", "new_state": "closed"},
        "translation": {"old_state": "half_open", "new_state": "closed"},
    }

    circuits["translation"].reset.side_effect = RuntimeError("reset failed")
    error_response = client.post("/api/admin/circuit-breakers/reset-all")

    assert error_response.status_code == 500
    assert error_response.json() == {"detail": "Internal server error"}
    assert "reset failed" not in error_response.text


def test_health_summary_aggregates_alerts_and_wraps_failures(
    client, circuit_breaker_client, monkeypatch
):
    health_status = {
        "overall_healthy": False,
        "summary": {"total": 3},
        "services": {"unhealthy": ["translation"]},
        "gpu_summary": {
            "alerts": [{"severity": "critical", "service": "asr", "device": 0, "message": "hot"}],
            "services_missing_gpu": ["tts"],
        },
    }
    monkeypatch.setattr(
        circuit_breaker_client,
        "get_health_status",
        AsyncMock(return_value=health_status),
    )
    monkeypatch.setattr(
        circuit_breaker_client,
        "get_degradation_status",
        AsyncMock(return_value={"current_mode": "fallback"}),
    )
    monkeypatch.setattr(
        circuit_breaker_client,
        "circuit_breakers",
        lambda: {"asr": _circuit("open"), "tts": _circuit("half_open")},
    )

    success_response = client.get("/api/health/summary")

    assert success_response.status_code == 200
    alert_types = {alert["type"] for alert in success_response.json()["alerts"]}
    assert alert_types == {
        "service_down",
        "circuit_open",
        "circuit_testing",
        "degraded_mode",
        "gpu_pressure",
        "gpu_unavailable",
    }

    monkeypatch.setattr(
        circuit_breaker_client,
        "get_health_status",
        AsyncMock(side_effect=RuntimeError("summary unavailable")),
    )
    error_response = client.get("/api/health/summary")

    assert error_response.status_code == 500
    assert error_response.json() == {"detail": "Internal server error"}
    assert "summary unavailable" not in error_response.text
