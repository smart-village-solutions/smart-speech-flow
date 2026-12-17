# services/api_gateway/routes/customer.py
"""
Customer-Routes für Session-Management
Ermöglicht Kunden das Beitreten und Aktivieren von Sessions
"""

import logging
from datetime import timedelta
from typing import Annotated, Any, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from pydantic import BaseModel, Field

from ..audio_storage import AudioVariant
from ..auth import optional_ssf_user
from ..clock import utc_now
from ..content_responses import (
    GuestContentResponse,
    GuestLanguagesResponse,
    ProvidedGuestContent,
    UnprovidedGuestContent,
    guest_content_response,
    guest_languages_response,
)
from ..content_retention import terminal_record_hours
from ..conversation_service import ConversationService
from ..dependencies import (
    get_conversation_service,
    get_guest_grace_window,
    get_realtime_ticket_store,
    get_session_lifecycle,
    get_session_manager,
    get_studio_content,
    get_studio_runtime_flow,
)
from ..log_safety import safe_language_code, safe_session_ref
from ..message_models import MESSAGE_VALIDATION_RESPONSE
from ..realtime_ticket import RealtimeTicketStore, RealtimeTicketUnavailable
from ..session_access import (
    GUEST_TOKEN_HEADER,
    guest_conflict,
    require_customer_session_key,
    require_guest_session_key,
    resolve_customer_session_key,
    session_not_active,
)
from ..session_lifecycle import (
    GuestConflictError,
    SessionLifecycleService,
    SessionNotFoundError,
    SessionTerminatedError,
    TenantConflictError,
    UnsupportedLanguageError,
)
from ..session_manager import TenantSessionManager
from ..session_models import ClientType, SessionStatus
from ..studio_content_service import ContentUnavailable, StudioContentService
from ..studio_locales import GUEST_LANGUAGES
from ..studio_runtime_flow import StudioRuntimeFlow, correlation_id_from_request
from ..tenant_context import reject_request_tenant_selectors
from ..tenant_session import TenantSessionKey

# Logger setup
logger = logging.getLogger(__name__)

# Router setup
router = APIRouter(
    prefix="/api/customer",
    tags=["customer"],
    dependencies=[Depends(reject_request_tenant_selectors)],
)

_SESSION_NOT_FOUND = "Session not found"
CUSTOMER_ROUTE_RESPONSES = {
    400: {"description": "Invalid customer session request"},
    404: {"description": _SESSION_NOT_FOUND},
    500: {"description": "Customer session operation failed"},
}
# The routes that act as the session's guest, and so require its token once claimed.
GUEST_ROUTE_RESPONSES = {
    **CUSTOMER_ROUTE_RESPONSES,
    409: {"description": "The session already has a guest"},
}


# Request/Response Models
class ActivateSessionRequest(BaseModel):
    session_id: str = Field(..., description="Session ID to activate")
    customer_language: str = Field(
        ..., description="Customer's preferred language code (e.g. 'en', 'de', 'ar')"
    )

    class Config:
        json_schema_extra = {"example": {"session_id": "ABC12345", "customer_language": "en"}}


class ActivateSessionResponse(BaseModel):
    session_id: str = Field(..., description="Activated session ID")
    status: str = Field(..., description="New session status (should be 'active')")
    customer_language: str = Field(..., description="Customer language that was set")
    message: str = Field(..., description="Success message")
    timestamp: str = Field(..., description="Activation timestamp")
    guest_token: Optional[str] = Field(
        None,
        description=(
            "Returned once, to the browser that claimed the session; "
            "send it as X-Guest-Token on every guest request"
        ),
    )


class ErrorResponse(BaseModel):
    error: str
    message: str
    timestamp: str
    session_id: Optional[str] = None


@router.delete(
    "/session/{session_id}/terminate",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="End the active conversation as its joined guest",
    responses=GUEST_ROUTE_RESPONSES,
)
async def terminate_customer_session(
    key: Annotated[TenantSessionKey, Depends(resolve_customer_session_key)],
    lifecycle: Annotated[SessionLifecycleService, Depends(get_session_lifecycle)],
    guest_token: Annotated[str | None, Header(alias=GUEST_TOKEN_HEADER)] = None,
) -> Response:
    try:
        await lifecycle.terminate_as_guest(key, guest_token)
    except GuestConflictError:
        raise guest_conflict() from None
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail=_SESSION_NOT_FOUND) from None
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/session/{session_id}/message",
    summary="Process a customer message",
    responses={**GUEST_ROUTE_RESPONSES, 422: MESSAGE_VALIDATION_RESPONSE},
)
async def send_customer_message(
    session_id: str,
    request: Request,
    key: Annotated[TenantSessionKey, Depends(require_customer_session_key)],
    conversations: Annotated[ConversationService, Depends(get_conversation_service)],
):
    return await conversations.process(key, ClientType.CUSTOMER, request)


@router.get("/session/{session_id}/messages", responses=GUEST_ROUTE_RESPONSES)
async def get_customer_messages(
    session_id: str,
    key: Annotated[TenantSessionKey, Depends(require_customer_session_key)],
    conversations: Annotated[ConversationService, Depends(get_conversation_service)],
) -> dict[str, object]:
    return {
        "session_id": session_id,
        "messages": await conversations.messages(key, ClientType.CUSTOMER),
    }


@router.get(
    "/session/{session_id}/audio/{message_id}/{variant}.wav",
    responses=GUEST_ROUTE_RESPONSES,
)
async def get_customer_audio(
    session_id: str,
    message_id: str,
    variant: AudioVariant,
    key: Annotated[TenantSessionKey, Depends(require_customer_session_key)],
    conversations: Annotated[ConversationService, Depends(get_conversation_service)],
) -> Response:
    return await conversations.audio(key, message_id, variant)


class GuestRealtimeTicketResponse(BaseModel):
    ticket: str
    expires_at: str


@router.post(
    "/session/{session_id}/realtime-ticket",
    responses={
        **GUEST_ROUTE_RESPONSES,
        400: {"description": "The session is not active"},
        503: {"description": "Ticket store unavailable"},
    },
)
async def issue_guest_realtime_ticket(
    session_id: str,
    key: Annotated[TenantSessionKey, Depends(require_customer_session_key)],
    sessions: Annotated[TenantSessionManager, Depends(get_session_manager)],
    store: Annotated[RealtimeTicketStore, Depends(get_realtime_ticket_store)],
) -> GuestRealtimeTicketResponse:
    # A socket opened before the guest claims the session would outlive the claim.
    if await sessions.get_session_status(key) != SessionStatus.ACTIVE:
        raise session_not_active()
    try:
        issued = await store.issue(key, "websocket", role="customer")
    except RealtimeTicketUnavailable:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Realtime ticket service unavailable",
        ) from None
    return GuestRealtimeTicketResponse(
        ticket=issued.ticket, expires_at=issued.expires_at.isoformat()
    )


@router.post(
    "/session/activate",
    status_code=status.HTTP_200_OK,
    summary="Aktiviert eine pending Session für den Kunden",
    description="Übernimmt eine Session vom pending in den active Status. Idempotent - kann mehrmals aufgerufen werden.",
    responses=GUEST_ROUTE_RESPONSES,
)
async def activate_session(
    request: ActivateSessionRequest,
    http_request: Request,
    principal: Annotated[dict[str, Any] | None, Depends(optional_ssf_user)],
    sessions: Annotated[TenantSessionManager, Depends(get_session_manager)],
    runtime_flow: Annotated[StudioRuntimeFlow | None, Depends(get_studio_runtime_flow)],
    lifecycle: Annotated[SessionLifecycleService, Depends(get_session_lifecycle)],
    guest_token: Annotated[Optional[str], Header(alias=GUEST_TOKEN_HEADER)] = None,
) -> ActivateSessionResponse:
    """
    Aktiviert eine Session für Customer-Teilnahme

    Workflow:
    1. Admin erstellt Session → Status: pending
    2. Kunde scannt QR-Code und wählt Sprache
    3. Frontend ruft diesen Endpoint auf → Status: active
    4. Beide können jetzt Nachrichten austauschen

    Args:
        request: Session-ID und Kundensprache

    Returns:
        ActivateSessionResponse: Bestätigung der Aktivierung

    Raises:
        404: Session nicht gefunden
        400: Session bereits terminiert oder andere Validierungsfehler
    """
    try:
        logger.info(
            "🎯 Session-Aktivierung angefordert | session_ref=%s customer_language=%s",
            safe_session_ref(request.session_id),
            safe_language_code(request.customer_language),
        )

        key = await require_customer_session_key(
            request.session_id, principal, sessions, guest_token
        )
        activation = await lifecycle.activate(
            key,
            request.customer_language,
            runtime_flow,
            lambda: correlation_id_from_request(http_request),
            guest_token=guest_token,
        )

        if activation.already_active:
            return ActivateSessionResponse(
                session_id=request.session_id,
                status=activation.session.status.value,
                customer_language=activation.session.customer_language,
                message=f"Session {request.session_id} ist bereits aktiv",
                timestamp=utc_now().isoformat(),
                guest_token=activation.guest_token,
            )

        return ActivateSessionResponse(
            session_id=request.session_id,
            status="active",
            customer_language=request.customer_language,
            message=f"Session {request.session_id} wurde erfolgreich aktiviert",
            timestamp=utc_now().isoformat(),
            guest_token=activation.guest_token,
        )

    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail=_SESSION_NOT_FOUND)
    except SessionTerminatedError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Session {request.session_id} wurde bereits beendet und kann nicht aktiviert werden",
        )
    except TenantConflictError as conflict:
        raise HTTPException(status_code=409, detail=conflict.code) from None
    except GuestConflictError:
        raise guest_conflict() from None
    except UnsupportedLanguageError:
        raise HTTPException(status_code=400, detail="UNSUPPORTED_LANGUAGE") from None


@router.get(
    "/session/{session_id}",
    summary="Session-Status für Kunden abrufen",
    description="Ermöglicht Kunden zu prüfen ob eine Session bereit ist",
    responses=GUEST_ROUTE_RESPONSES,
)
async def get_customer_session_status(
    session_id: str,
    key: Annotated[TenantSessionKey, Depends(require_customer_session_key)],
    sessions: Annotated[TenantSessionManager, Depends(get_session_manager)],
) -> dict[str, object]:
    """
    Session-Status für Customer-Interface abrufen

    Weniger Details als die Admin-Variante, fokussiert auf Customer-Bedürfnisse
    """
    session = await sessions.get_session(key)
    if session is None:
        raise HTTPException(status_code=404, detail=_SESSION_NOT_FOUND)

    return {
        "session_id": session_id,
        "status": session.status.value,
        "customer_language": session.customer_language,
        "admin_connected": session.admin_connected,
        "customer_connected": session.customer_connected,
        "is_active": session.status == SessionStatus.ACTIVE,
        "can_send_messages": session.status == SessionStatus.ACTIVE,
        "created_at": session.created_at.isoformat(),
        "warning_at": session.warning_at().isoformat(),
        "timeout_at": session.next_timeout_at().isoformat(),
    }


@router.get(
    "/session/{session_id}/languages",
    response_model=GuestLanguagesResponse,
    summary="The guest languages, with Studio's names and icons where Studio provides them",
    responses=CUSTOMER_ROUTE_RESPONSES,
)
async def get_guest_languages(
    session_id: str,
    request: Request,
    key: Annotated[TenantSessionKey, Depends(require_guest_session_key)],
    content: Annotated[StudioContentService, Depends(get_studio_content)],
) -> GuestLanguagesResponse:
    try:
        tenant = await content.tenant_content(
            key.tenant_id, correlation_id_from_request(request), endpoint="guest_languages"
        )
    except ContentUnavailable:
        tenant = None
    return guest_languages_response(tenant)


@router.get(
    "/session/{session_id}/content/{language}",
    response_model=GuestContentResponse,
    summary="The live storage mode and Studio's guest texts and form for one language",
    responses={**CUSTOMER_ROUTE_RESPONSES, 404: {"description": "Session or language not found"}},
)
async def get_guest_content(
    session_id: str,
    language: str,
    request: Request,
    key: Annotated[TenantSessionKey, Depends(require_guest_session_key)],
    content: Annotated[StudioContentService, Depends(get_studio_content)],
    sessions: Annotated[TenantSessionManager, Depends(get_session_manager)],
    grace_window: Annotated[timedelta, Depends(get_guest_grace_window)],
) -> ProvidedGuestContent | UnprovidedGuestContent:
    if language not in GUEST_LANGUAGES:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Language not supported")
    guest = await content.guest_content(key.tenant_id, correlation_id_from_request(request))
    response = guest_content_response(guest, language)
    response.feedback_available_after_end = grace_window > timedelta(0)
    if response.feedback_available_after_end:
        session = await sessions.get_session(key)
        if session is not None and session.terminated_at is not None:
            retained_for = timedelta(hours=terminal_record_hours())
            response.feedback_available_until = session.terminated_at + min(
                grace_window, retained_for
            )
    return response


@router.get(
    "/languages/supported",
    summary="Unterstützte Sprachen für Kunden abrufen",
    description="Liste aller verfügbaren Sprachen für die Session-Aktivierung",
    responses={500: {"description": "Supported language lookup failed"}},
)
async def get_supported_languages_for_customers() -> dict[str, object]:
    """
    Customer-spezifische Sprachen-Liste

    Kann sich von der Admin-Liste unterscheiden (z.B. andere Sortierung/Gruppierung)
    """
    # Reuse die existierende Implementierung
    from .session import get_supported_languages

    return await get_supported_languages()
