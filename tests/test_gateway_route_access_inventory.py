"""Every gateway route declares an authentication policy or a reviewed exception."""

from fastapi.testclient import TestClient

from services.api_gateway.app import create_app
from services.api_gateway.auth import require_ssf_user
from services.api_gateway.session_access import require_customer_session_key, require_guest_session_key
from services.api_gateway.websocket_polling_routes import require_customer_polling_key

AUTH_DEPENDENCIES = {
    require_ssf_user,
    require_customer_session_key,
    require_customer_polling_key,
    require_guest_session_key,
}

ROUTE_EXCEPTIONS = {
    ("GET", "/health"): "Gateway liveness",
    ("GET", "/api/login/tenants"): "Pre-login tenant selection",
    ("GET", "/languages"): "Legacy public language list",
    ("GET", "/api/languages/supported"): "Public language list",
    ("GET", "/api/customer/languages/supported"): "Public guest language list",
    ("GET", "/api/content/installation"): "Pre-login content",
    ("POST", "/api/customer/session/activate"): "Redeems the session's join credential",
    ("POST", "/api/feedback"): "Validates an eligible completed conversation",
    ("POST", "/api/recording/key-confirmation/lookup"): "Checks the one-time paper-device token",
    ("POST", "/api/recording/key-confirmation/confirm"): "Checks the one-time paper-device token",
    ("POST", "/api/recording/key-confirmation/decline"): "Checks the one-time paper-device token",
    ("GET", "/api/v1/languages"): "Validates the laboratory API key in the handler",
    ("POST", "/api/v1/translate"): "Validates the laboratory API key in the handler",
    ("GET", "/internal/text-translation/activity"): "Checks the internal shared token in the handler",
    ("GET", "/metrics"): "Prometheus only at the production ingress",
    ("GET", "/api/websocket/monitoring/health"): "Internal aggregate probe at the production ingress",
    ("WS", "/ws/admin/{session_id}"): "Redeems the one-use admin ticket during the handshake",
    ("WS", "/ws/customer/{session_id}"): "Redeems the one-use guest ticket during the handshake",
}


def _routes(routes, prefix="", inherited=()):
    for route in routes:
        if hasattr(route, "original_router"):
            context = route.include_context
            yield from _routes(
                route.original_router.routes,
                prefix + context.prefix,
                (*inherited, *(dep.dependency for dep in context.dependencies)),
            )
        else:
            yield prefix, route, inherited


def _is_authenticated(dependant):
    if dependant is None:
        return False
    return any(
        dependency.call in AUTH_DEPENDENCIES or _is_authenticated(dependency)
        for dependency in dependant.dependencies
    )


def test_every_production_gateway_route_has_an_explicit_access_policy(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    exceptions = set()
    for prefix, route, inherited in _routes(create_app().routes):
        if AUTH_DEPENDENCIES.intersection(inherited) or _is_authenticated(
            getattr(route, "dependant", None)
        ):
            continue
        exceptions.update((method, prefix + route.path) for method in getattr(route, "methods", ["WS"]))
    assert exceptions == set(ROUTE_EXCEPTIONS)


def test_production_gateway_disables_api_documentation(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    client = TestClient(create_app())
    for path in ("/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc"):
        assert client.get(path).status_code == 404
