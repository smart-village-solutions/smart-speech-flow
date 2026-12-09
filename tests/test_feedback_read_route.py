"""The HTTP contract for the Studio-facing feedback read endpoints.

Authenticated, unlike POST /api/feedback: these serve Studio staff, so the
tenant comes from the signed studio_tenant_id claim and never from the request.
"""

from datetime import datetime, timezone
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from services.api_gateway.app import app
from services.api_gateway.auth import require_ssf_user
from services.api_gateway.routes.feedback import get_feedback_read_service
from services.api_gateway.tenant_context import require_studio_tenant_context

REVISION = "sha256:" + "a" * 64
TENANT = "tenant-kassel"
RECORD_ID = UUID("11111111-2222-3333-4444-555555555555")
CREATED = datetime(2026, 9, 11, 10, 30, tzinfo=timezone.utc)
EXPIRES = datetime(2027, 9, 11, 10, 30, tzinfo=timezone.utc)


def _summary(**overrides):
    from services.api_gateway.feedback.read import FeedbackSummary

    fields = {
        "feedback_id": RECORD_ID,
        "session_ref": "b" * 32,
        "translation_quality": 4,
        "performance": 5,
        "usability": 3,
        "net_promoter_score": 9,
        "has_improvements": True,
        "form_version": "v1",
        "analytics_state": "delivered",
        "created_at": CREATED,
        "expires_at": EXPIRES,
        "audience": "guest",
        "form_source": "studio",
        "configuration_revision": REVISION,
        "locale": "en",
        "numeric_answers": {
            "translationQuality": 4,
            "performance": 5,
            "usability": 3,
            "recommendation": 9,
        },
        "form_snapshot": [{"id": "translationQuality", "type": "rating", "min": 1, "max": 5}],
    }
    fields.update(overrides)
    return FeedbackSummary(**fields)


class StubReadService:
    def __init__(self, *, summaries=None):
        self.summaries = summaries if summaries is not None else [_summary()]
        self.listed: list = []

    async def list_for_tenant(self, *, tenant_id, accessed_by, limit, offset):
        self.listed.append((tenant_id, accessed_by, limit, offset))
        return self.summaries


@pytest.fixture
def client_for():
    def build(service) -> TestClient:
        # tests/conftest.py pins every test to tenant-test by overriding
        # require_studio_tenant_context itself. Removed here so the real
        # dependency runs and the tenant has to come from the claims below --
        # which is the behaviour these tests exist to prove.
        app.dependency_overrides.pop(require_studio_tenant_context, None)
        app.dependency_overrides[get_feedback_read_service] = lambda: service
        app.dependency_overrides[require_ssf_user] = lambda: {
            "sub": "operator-1",
            "_ssf_verified_tenant_id": TENANT,
            "realm_access": {"roles": ["ssf-user"]},
        }
        return TestClient(app)

    yield build
    app.dependency_overrides.pop(get_feedback_read_service, None)
    app.dependency_overrides.pop(require_ssf_user, None)


def test_the_list_is_scoped_to_the_tenant_in_the_signed_claim(client_for) -> None:
    service = StubReadService()

    response = client_for(service).get("/api/feedback")

    assert response.status_code == 200
    assert service.listed == [(TENANT, "operator-1", 50, 0)]
    assert response.json()["items"][0]["feedback_id"] == str(RECORD_ID)


class StubDetailService(StubReadService):
    def __init__(self, *, detail=None, missing=False):
        super().__init__()
        self._detail = detail
        self._missing = missing
        self.read: list = []

    async def read_for_tenant(self, *, feedback_id, tenant_id, accessed_by, active_only=False):
        from services.api_gateway.feedback.read import FeedbackNotFound

        self.read.append((feedback_id, tenant_id, accessed_by))
        if self._missing:
            raise FeedbackNotFound("no such record for this tenant")
        return self._detail


def _detail(**overrides):
    from services.api_gateway.feedback.read import FeedbackDetail

    fields = {
        "summary": _summary(),
        "improvements": "More languages please.",
        "text_answers": {"improvementIdeas": "More languages please."},
    }
    fields.update(overrides)
    return FeedbackDetail(**fields)


def test_the_detail_route_discloses_the_free_text(client_for) -> None:
    service = StubDetailService(detail=_detail())

    response = client_for(service).get(f"/api/feedback/{RECORD_ID}")

    assert response.status_code == 200
    assert response.json()["improvements"] == "More languages please."
    assert service.read == [(RECORD_ID, TENANT, "operator-1")]


def test_a_listed_item_carries_the_form_and_answers_by_id(client_for) -> None:
    item = client_for(StubReadService()).get("/api/feedback").json()["items"][0]

    assert item == {
        "feedback_id": str(RECORD_ID),
        "session_ref": "b" * 32,
        "translation_quality": 4,
        "performance": 5,
        "usability": 3,
        "net_promoter_score": 9,
        "has_improvements": True,
        "form_version": "v1",
        "analytics_state": "delivered",
        "created_at": "2026-09-11T10:30:00Z",
        "expires_at": "2027-09-11T10:30:00Z",
        "audience": "guest",
        "form_source": "studio",
        "configuration_revision": REVISION,
        "locale": "en",
        "numeric_answers": {
            "translationQuality": 4,
            "performance": 5,
            "usability": 3,
            "recommendation": 9,
        },
        "form_snapshot": [{"id": "translationQuality", "type": "rating", "min": 1, "max": 5}],
    }


def test_a_row_without_the_bundled_ids_lists_null_ratings(client_for) -> None:
    summary = _summary(
        translation_quality=None,
        performance=None,
        usability=None,
        net_promoter_score=None,
        numeric_answers={"clarity": 6},
    )

    item = client_for(StubReadService(summaries=[summary])).get("/api/feedback").json()["items"][0]

    assert item["translation_quality"] is None
    assert item["numeric_answers"] == {"clarity": 6}


def test_the_detail_route_discloses_every_text_answer(client_for) -> None:
    detail = _detail(text_answers={"improvementIdeas": "More languages please.", "notes": "n"})

    response = client_for(StubDetailService(detail=detail)).get(f"/api/feedback/{RECORD_ID}")

    assert response.json()["text_answers"] == {
        "improvementIdeas": "More languages please.",
        "notes": "n",
    }


def test_a_record_belonging_to_another_tenant_is_not_found(client_for) -> None:
    service = StubDetailService(missing=True)

    response = client_for(service).get(f"/api/feedback/{RECORD_ID}")

    assert response.status_code == 404


def test_the_list_never_carries_free_text(client_for) -> None:
    """has_improvements reports that text exists; the text stays behind detail."""
    response = client_for(StubReadService()).get("/api/feedback")

    item = response.json()["items"][0]
    assert "improvements" not in item
    assert item["has_improvements"] is True


def test_a_tenant_selector_in_the_query_string_is_rejected(client_for) -> None:
    response = client_for(StubReadService()).get("/api/feedback?tenant_id=other-tenant")

    assert response.status_code == 400


@pytest.fixture
def unauthenticated_client():
    """No require_ssf_user override: the route must refuse on its own."""
    service = StubDetailService(detail=_detail())
    # Strip the conftest principal too, or these requests arrive authenticated.
    app.dependency_overrides.pop(require_ssf_user, None)
    app.dependency_overrides.pop(require_studio_tenant_context, None)
    app.dependency_overrides[get_feedback_read_service] = lambda: service
    yield TestClient(app)
    app.dependency_overrides.pop(get_feedback_read_service, None)


def test_listing_is_refused_without_authentication(unauthenticated_client) -> None:
    assert unauthenticated_client.get("/api/feedback").status_code in (401, 403)


def test_reading_is_refused_without_authentication(unauthenticated_client) -> None:
    response = unauthenticated_client.get(f"/api/feedback/{RECORD_ID}")

    assert response.status_code in (401, 403)
    assert "More languages" not in response.text


def test_reading_answers_503_when_the_read_role_is_unconfigured() -> None:
    """A deployment that never granted Studio read access still serves POST."""
    app.dependency_overrides[require_ssf_user] = lambda: {
        "sub": "operator-1",
        "_ssf_verified_tenant_id": TENANT,
        "realm_access": {"roles": ["ssf-user"]},
    }
    try:
        response = TestClient(app).get("/api/feedback")
    finally:
        app.dependency_overrides.pop(require_ssf_user, None)

    assert response.status_code == 503


class RaisingReadService:
    """A read service whose every call fails with the given exception."""

    def __init__(self, error: Exception) -> None:
        self._error = error

    async def list_for_tenant(self, **_):
        raise self._error

    async def read_for_tenant(self, **_):
        raise self._error


def test_an_undecryptable_record_is_reported_as_such(client_for) -> None:
    """A wrong or rotated key must not surface as a bare 500 with no reason."""
    from services.api_gateway.feedback.read import FeedbackTextUnreadable

    service = RaisingReadService(FeedbackTextUnreadable("did not authenticate"))

    response = client_for(service).get(f"/api/feedback/{RECORD_ID}")

    assert response.status_code == 500
    assert "decrypt" in response.json()["detail"]


@pytest.mark.parametrize("path", ["/api/feedback", f"/api/feedback/{RECORD_ID}"])
def test_an_unreachable_store_answers_a_retryable_503(client_for, path) -> None:
    from services.api_gateway.feedback.repository import FeedbackStorageUnavailable

    service = RaisingReadService(FeedbackStorageUnavailable("unreachable"))

    response = client_for(service).get(path)

    assert response.status_code == 503
    assert response.headers["Retry-After"] == "30"


@pytest.mark.parametrize("endpoint", ["report", str(RECORD_ID)])
def test_studio_review_requires_its_own_permission(client_for, endpoint) -> None:
    service = StubDetailService(detail=_detail())
    response = client_for(service).get(
        f"/api/admin/feedback/review/{endpoint}",
        params={"start": CREATED.isoformat(), "end": EXPIRES.isoformat()},
    )
    assert response.status_code == 403
    assert service.read == []
    assert service.listed == []


@pytest.mark.parametrize("locale", ["en", "en-u-ca-gregory", "de-x-private"])
def test_studio_report_uses_verified_actor_and_returns_totals_separately(
    client_for, locale
) -> None:
    from services.api_gateway.feedback.read import FeedbackLanguageCount, FeedbackReport

    class ReportService:
        async def report_for_tenant(self, *, tenant_id, accessed_by, filters):
            assert (tenant_id, accessed_by) == (TENANT, "operator-1")
            assert (filters.language, filters.limit, filters.offset) == (locale, 1, 25)
            return FeedbackReport(
                [_summary()],
                [FeedbackLanguageCount("en", 39)],
                [FeedbackLanguageCount("en", 39), FeedbackLanguageCount(None, 3)],
                [],
            )

    client = client_for(ReportService())
    app.dependency_overrides[require_ssf_user] = lambda: {
        "sub": "operator-1",
        "_ssf_verified_tenant_id": TENANT,
        "ssf_permissions": ["ssf.feedback.review"],
    }
    params = {
        "start": CREATED.isoformat(),
        "end": EXPIRES.isoformat(),
        "language": locale,
        "limit": 1,
        "offset": 25,
    }
    response = client.get("/api/admin/feedback/review/report", params=params)
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    assert response.json()["total"] == 39
    assert len(response.json()["items"]) == 1
    assert "text_answers" not in response.json()["items"][0]
    assert (
        client.get(
            "/api/admin/feedback/review/report", params={**params, "tenantId": "other"}
        ).status_code
        == 400
    )


def test_studio_detail_translates_only_after_the_scoped_audited_read(
    client_for, monkeypatch
) -> None:
    from services.api_gateway.feedback.read import FeedbackNotFound
    from services.api_gateway.feedback.translation import FeedbackTranslation

    class DetailService:
        authorized_read = False

        async def read_for_tenant(self, *, feedback_id, tenant_id, accessed_by, active_only):
            assert (tenant_id, accessed_by, active_only) == (TENANT, "operator-1", True)
            if feedback_id != RECORD_ID:
                raise FeedbackNotFound()
            self.authorized_read = True
            return _detail()

    service = DetailService()

    async def translate(answers, locale, service_translator, detector):
        assert service.authorized_read
        assert (answers, locale) == (_detail().text_answers, "en")
        return {"improvementIdeas": FeedbackTranslation("translated", "en", "Bitte mehr Sprachen.")}

    client = client_for(service)
    app.dependency_overrides[require_ssf_user] = lambda: {
        "sub": "operator-1",
        "_ssf_verified_tenant_id": TENANT,
        "ssf_permissions": ["ssf.feedback.review"],
    }
    monkeypatch.setattr("services.api_gateway.routes.feedback.translate_feedback", translate)
    assert (
        client.get("/api/admin/feedback/review/11111111-2222-4333-8444-555555555556").status_code
        == 404
    )
    response = client.get(f"/api/admin/feedback/review/{RECORD_ID}")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    assert response.json()["text_answers"]["improvementIdeas"] == _detail().improvements
    assert response.json()["translations"]["improvementIdeas"]["text"] == "Bitte mehr Sprachen."
