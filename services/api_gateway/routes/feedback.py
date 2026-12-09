"""POST /api/feedback, and the authorised Studio read path over it.

The submit route is unauthenticated by design: the customer flow has no
Keycloak identity, matching routes/customer.py and the trust boundary in
docs/architecture/sva-studio-control-plane.md, which keeps customers with SSF
session tokens outside Studio IAM.

The read routes are the opposite. They serve Studio staff, so they take the
tenant from the verified issuer through
require_studio_tenant_context, which also rejects any tenant selector supplied
by the request. No handler may read across tenants on a caller's say-so.

No handler here may put a free-text answer into a response or a log. The
single exception is the detail route, which exists to disclose it to an
authorised operator and writes an access audit row for every disclosure. The
submit routes' 422s carry no submitted value at all (ValueFreeValidationRoute).
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request, Response, status
from pydantic import AwareDatetime, BaseModel

from ..auth import require_ssf_privileged_user
from ..dependencies import (
    get_feedback_language_detector,
    get_text_translation_service,
    optional_container,
)
from ..feedback.answers import FeedbackFormChanged
from ..feedback.forms import FeedbackFormUnavailable
from ..feedback.models import (
    FEEDBACK_LOCALE_SEGMENTS,
    FeedbackAcceptedResponse,
    FeedbackSubmission,
    FeedbackTextTooLong,
)
from ..feedback.read import (
    FeedbackDetail,
    FeedbackLanguageCount,
    FeedbackNotFound,
    FeedbackReadService,
    FeedbackScoreCount,
    FeedbackSummary,
    FeedbackTextUnreadable,
)
from ..feedback.repository import FeedbackReportFilter, FeedbackStorageUnavailable
from ..feedback.service import FeedbackRequestInvalid, FeedbackService, UnknownSession
from ..feedback.translation import FeedbackLanguageDetector, FeedbackTranslation, translate_feedback
from ..recording.permissions import require_permission
from ..studio_runtime_flow import correlation_id_from_request
from ..tenant_context import StudioTenantContext, require_studio_tenant_context
from ..text_translation import TextTranslationService
from ..value_free_validation import ValueFreeValidationRoute

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["feedback"], route_class=ValueFreeValidationRoute)


_RETRY_AFTER_SECONDS = "30"


def get_feedback_service(request: Request):
    """FastAPI provider for the app container's submission service.

    None when the feedback store is unconfigured or could not be reached at
    startup. The gateway serves the whole conversation pipeline, so that
    degrades submissions to a retryable 503 rather than refusing to boot.
    """
    service = getattr(optional_container(request), "feedback_service", None)
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Feedback is temporarily unavailable; please retry",
            headers={"Retry-After": _RETRY_AFTER_SECONDS},
        )
    return service


FEEDBACK_SUBMIT_RESPONSES: dict[int | str, dict[str, object]] = {
    404: {"description": "The named session is not known"},
    409: {"description": "feedback_form_changed: the answers do not fit the current form"},
    422: {"description": "The body is invalid; no submitted value is echoed"},
    503: {"description": "Studio or the feedback store is unavailable; retry"},
}


def _coded(status_code: int, code: str, message: str, **headers: str) -> HTTPException:
    """The gateway's coded error envelope, which the frontend reads as `detail.error_code`."""
    return HTTPException(
        status_code=status_code,
        detail={"error_code": code, "message": message},
        headers=headers or None,
    )


@contextmanager
def submission_errors() -> Iterator[None]:
    """Each refusal as fixed text. Every `from None` keeps a submitted value out of the chain."""
    try:
        yield
    except UnknownSession:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The session is not known",
        ) from None
    except FeedbackTextTooLong as error:
        # The exception carries the limit, never the text.
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        ) from None
    except FeedbackRequestInvalid as error:
        raise _coded(422, "feedback_request_invalid", str(error)) from None
    except FeedbackFormChanged:
        raise _coded(
            409,
            "feedback_form_changed",
            "The feedback form has changed; reload it and answer again",
        ) from None
    except FeedbackFormUnavailable:
        logger.warning("Feedback form unavailable")
        raise _coded(
            503,
            "feedback_form_unavailable",
            "The feedback form cannot be checked right now; please retry",
            **{"Retry-After": _RETRY_AFTER_SECONDS},
        ) from None
    except FeedbackStorageUnavailable:
        # No exception text: an asyncpg error carries the bound parameters,
        # and the free text is one of them.
        logger.warning("Feedback storage unavailable")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Feedback could not be stored; please retry",
            headers={"Retry-After": _RETRY_AFTER_SECONDS},
        ) from None


@router.post(
    "/feedback",
    status_code=status.HTTP_201_CREATED,
    summary="Submit voluntary feedback for a session",
    responses=FEEDBACK_SUBMIT_RESPONSES,
)
async def submit_feedback(
    submission: Annotated[FeedbackSubmission, Body()],
    request: Request,
    service: Annotated[FeedbackService, Depends(get_feedback_service)],
) -> FeedbackAcceptedResponse:
    """Guest and installation feedback, as a v2 body or, until PR 13 ships, a v1 body."""
    with submission_errors():
        feedback_id = await service.submit(
            submission, correlation_id=correlation_id_from_request(request)
        )
    return FeedbackAcceptedResponse(feedback_id=feedback_id)


DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 200


class FeedbackSummaryResponse(BaseModel):
    """A listed record. Carries no free text, only whether any exists.

    The four rating fields are those bundled question ids' answers, or null;
    `numeric_answers` holds every number by question id, and `form_snapshot`
    the questions they answered.
    """

    feedback_id: UUID
    session_ref: str
    translation_quality: int | None
    performance: int | None
    usability: int | None
    net_promoter_score: int | None
    has_improvements: bool
    form_version: str
    analytics_state: str
    created_at: datetime
    expires_at: datetime
    audience: str
    form_source: str
    configuration_revision: str | None
    locale: str | None
    numeric_answers: dict[str, int]
    form_snapshot: list[dict[str, Any]]

    @classmethod
    def of(cls, summary: FeedbackSummary) -> "FeedbackSummaryResponse":
        return cls(**asdict(summary))


class FeedbackListResponse(BaseModel):
    """One page of a tenant's feedback."""

    items: list[FeedbackSummaryResponse]


class FeedbackReportResponse(FeedbackListResponse):
    """Aggregates cover all matching submissions, independently of page size."""

    total: int
    languages: list[FeedbackLanguageCount]
    language_options: list[FeedbackLanguageCount]
    ratings: list[FeedbackScoreCount]


def report_filters(
    start: AwareDatetime,
    end: AwareDatetime,
    limit: Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)] = DEFAULT_PAGE_SIZE,
    offset: Annotated[int, Query(ge=0, le=2_147_483_647)] = 0,
    language: Annotated[
        str | None, Query(pattern=rf"^(?:none|{FEEDBACK_LOCALE_SEGMENTS})$", max_length=35)
    ] = None,
) -> FeedbackReportFilter:
    if start >= end:
        raise HTTPException(422, "Start must precede end")
    return FeedbackReportFilter(start, end, language, limit, offset)


def get_feedback_read_service(request: Request):
    """FastAPI provider for the authorised read path.

    None when the read role is unconfigured, which is a supported deployment:
    a site that never granted Studio read access should answer 503 here while
    POST /api/feedback keeps working.
    """
    service = getattr(optional_container(request), "feedback_read_service", None)
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Feedback reading is temporarily unavailable; please retry",
            headers={"Retry-After": _RETRY_AFTER_SECONDS},
        )
    return service


@router.get(
    "/feedback",
    summary="List this tenant's feedback submissions",
)
async def list_feedback(
    context: Annotated[StudioTenantContext, Depends(require_studio_tenant_context)],
    claims: Annotated[dict, Depends(require_ssf_privileged_user)],
    service: Annotated[FeedbackReadService, Depends(get_feedback_read_service)],
    limit: Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)] = DEFAULT_PAGE_SIZE,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> FeedbackListResponse:
    try:
        summaries = await service.list_for_tenant(
            tenant_id=context.tenant_id,
            accessed_by=_operator(claims),
            limit=limit,
            offset=offset,
        )
    except FeedbackStorageUnavailable:
        raise _read_unavailable() from None
    return FeedbackListResponse(
        items=[FeedbackSummaryResponse.of(summary) for summary in summaries]
    )


def _operator(claims: dict) -> str:
    """Who the audit row names. `sub` is the only claim guaranteed present."""
    subject = claims.get("sub")
    return subject if isinstance(subject, str) and subject else "unknown"


async def _feedback_report(
    service: FeedbackReadService, tenant_id: str, operator: str, filters: FeedbackReportFilter
) -> FeedbackReportResponse:
    try:
        report = await service.report_for_tenant(
            tenant_id=tenant_id, accessed_by=operator, filters=filters
        )
    except FeedbackStorageUnavailable:
        raise _read_unavailable() from None
    return FeedbackReportResponse(
        items=[FeedbackSummaryResponse.of(item) for item in report.items],
        total=sum(bucket.count for bucket in report.languages),
        languages=report.languages,
        language_options=report.language_options,
        ratings=report.ratings,
    )


class FeedbackDetailResponse(FeedbackSummaryResponse):
    """A listed record plus the text it was hiding. Audited on every read.

    `improvements` is the `improvementIdeas` answer; `text_answers` holds every
    text answer by question id.
    """

    improvements: str | None
    text_answers: dict[str, str]

    @classmethod
    def of_detail(cls, detail: FeedbackDetail) -> "FeedbackDetailResponse":
        return cls(
            **asdict(detail.summary),
            improvements=detail.improvements,
            text_answers=detail.text_answers,
        )


@router.get(
    "/feedback/{feedback_id}",
    summary="Read one feedback submission, including its free text",
)
async def read_feedback(
    feedback_id: UUID,
    context: Annotated[StudioTenantContext, Depends(require_studio_tenant_context)],
    claims: Annotated[dict, Depends(require_ssf_privileged_user)],
    service: Annotated[FeedbackReadService, Depends(get_feedback_read_service)],
) -> FeedbackDetailResponse:
    detail = await _feedback_detail(service, feedback_id, context.tenant_id, _operator(claims))
    return FeedbackDetailResponse.of_detail(detail)


async def _feedback_detail(
    service: FeedbackReadService,
    feedback_id: UUID,
    tenant_id: str,
    operator: str,
    *,
    active_only: bool = False,
) -> FeedbackDetail:
    try:
        return await service.read_for_tenant(
            feedback_id=feedback_id,
            tenant_id=tenant_id,
            accessed_by=operator,
            active_only=active_only,
        )
    except FeedbackNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No such feedback record",
        ) from None
    except FeedbackTextUnreadable:
        # Not retryable and not the caller's fault: the record exists but the
        # deployment's key cannot open it. Said explicitly, because a bare 500
        # sends an operator looking for a crash rather than at the key.
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The stored text could not be decrypted with the configured key",
        ) from None
    except FeedbackStorageUnavailable:
        raise _read_unavailable() from None


class StudioFeedbackDetailResponse(FeedbackDetailResponse):
    translations: dict[str, FeedbackTranslation]


@router.get(
    "/admin/feedback/review/report", summary="Report feedback across the authorized review scope"
)
async def studio_feedback_report(
    response: Response,
    context: Annotated[StudioTenantContext, Depends(require_studio_tenant_context)],
    claims: Annotated[dict, Depends(require_permission("ssf.feedback.review"))],
    service: Annotated[FeedbackReadService, Depends(get_feedback_read_service)],
    filters: Annotated[FeedbackReportFilter, Depends(report_filters)],
) -> FeedbackReportResponse:
    response.headers["Cache-Control"] = "no-store"
    return await _feedback_report(service, context.tenant_id, _operator(claims), filters)


@router.get(
    "/admin/feedback/review/{feedback_id}",
    summary="Review one feedback submission with German translations",
)
async def studio_feedback_detail(
    feedback_id: UUID,
    response: Response,
    context: Annotated[StudioTenantContext, Depends(require_studio_tenant_context)],
    claims: Annotated[dict, Depends(require_permission("ssf.feedback.review"))],
    service: Annotated[FeedbackReadService, Depends(get_feedback_read_service)],
    translator: Annotated[TextTranslationService | None, Depends(get_text_translation_service)],
    detector: Annotated[FeedbackLanguageDetector | None, Depends(get_feedback_language_detector)],
) -> StudioFeedbackDetailResponse:
    detail = await _feedback_detail(
        service, feedback_id, context.tenant_id, _operator(claims), active_only=True
    )
    translations = await translate_feedback(
        detail.text_answers, detail.summary.locale, translator, detector
    )
    response.headers["Cache-Control"] = "no-store"
    return StudioFeedbackDetailResponse(
        **FeedbackDetailResponse.of_detail(detail).model_dump(),
        translations=translations,
    )


def _read_unavailable() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Feedback could not be read; please retry",
        headers={"Retry-After": _RETRY_AFTER_SECONDS},
    )
