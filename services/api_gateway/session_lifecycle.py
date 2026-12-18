"""Session lifecycle for tenant conversations: create, look up, terminate, list and activate.

The admin and customer routes map what this service returns or raises onto
their status codes and bodies; the decisions themselves live here (#228 task 2.3).
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Optional

from .guest_token import claim_guest_token, guest_token_admits
from .keyed_locks import KeyedLocks
from .log_safety import safe_session_ref, sanitize_log_value
from .message_models import SUPPORTED_LANGUAGES, somali_available_for
from .session_manager import TenantSessionManager
from .session_models import Session, SessionStatus
from .studio_content_service import StudioContentService
from .studio_runtime_flow import StudioRuntimeFlow
from .studio_runtime_token import StudioTokenError
from .studio_runtime_v2_client import TENANT_CONFLICT_CODES, StudioRuntimeV2ClientError
from .tenant_session import TenantSessionKey

logger = logging.getLogger(__name__)

_SUPPORTED_CUSTOMER_LANGUAGES = tuple(SUPPORTED_LANGUAGES)
# A logged language is looked up here, so the value written to the log is one of these
# constants and never the code the request carried.
_LOGGED_LANGUAGES = {code: code for code in _SUPPORTED_CUSTOMER_LANGUAGES}


def _logged_language(code: Optional[str]) -> str:
    return _LOGGED_LANGUAGES.get(code or "", "unsupported")


class UnsupportedLanguageError(ValueError):
    """The requested language is unavailable for this conversation."""


class SessionNotFoundError(LookupError):
    """No session under the key, or it disappeared while the request ran."""


class NoActiveSessionError(LookupError):
    """The tenant has no pending or active session matching the lookup."""


class SessionTerminatedError(Exception):
    """A terminated session cannot be activated again."""


class TenantConflictError(Exception):
    """Studio says the tenant may not start a session at all."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class GuestConflictError(Exception):
    """Another browser already holds this session's guest token."""


@dataclass(frozen=True, slots=True)
class Activation:
    session: Session
    already_active: bool
    # Returned by the activation that claimed the session.
    guest_token: Optional[str] = None


class SessionLifecycleService:
    """Owns what the lifecycle routes decide; the routes keep only HTTP mapping."""

    def __init__(
        self, sessions: TenantSessionManager, *, studio_content: StudioContentService | None = None
    ) -> None:
        self._sessions = sessions
        self._studio_content = studio_content
        # Consent is captured across an awaited Studio read and an awaited save;
        # a second join of the same session must wait and find it active.
        self._activation_locks: KeyedLocks[TenantSessionKey] = KeyedLocks()

    async def create(
        self,
        tenant_id: str,
        configuration_revision: str,
        *,
        owner_ref: str,
    ) -> Session:
        """A new admin session on the read's revision; it ends the owner's previous one."""
        return await self._sessions.create_admin_session(
            tenant_id, configuration_revision, owner_ref=owner_ref
        )

    async def current(
        self, tenant_id: str, session_id: Optional[str], *, owner_ref: str
    ) -> Session:
        """The admin's active session, or the named one while it is not terminated.

        Named or not, only the requesting admin's own sessions count (#476).

        Raises:
            NoActiveSessionError: nothing pending or active matches.
            SessionNotFoundError: the match disappeared before it could be read.
            ValueError: several sessions are active and none was named.
        """
        active_session_data = await self._sessions.get_active_session(
            session_id=session_id,
            tenant_id=tenant_id,
            owner_ref=owner_ref,
        )
        if not active_session_data:
            raise NoActiveSessionError
        session = await self._sessions.get_session(
            TenantSessionKey(tenant_id, active_session_data["id"])
        )
        if session is None:
            raise SessionNotFoundError
        return session

    async def terminate(self, key: TenantSessionKey) -> bool:
        """End the session; False when it had already ended, which changes nothing."""
        session = await self._sessions.get_session(key)
        if session is None:
            raise SessionNotFoundError
        if session.status == SessionStatus.TERMINATED:
            return False
        await self._sessions.terminate_session(key, "manual_admin_termination")
        return True

    async def terminate_as_guest(self, key: TenantSessionKey, guest_token: str | None) -> None:
        """Only a guest bound to a conversation can end it for both sides."""
        session = await self._sessions.get_session(key)
        if session is None:
            raise SessionNotFoundError
        if session.guest_token_hash is None or not guest_token_admits(
            session.guest_token_hash, guest_token
        ):
            raise GuestConflictError
        if session.status == SessionStatus.TERMINATED:
            return  # The other participant confirmed after the route resolved the key.
        if session.status != SessionStatus.ACTIVE:
            raise SessionNotFoundError
        await self._sessions.terminate_session(key, "manual_termination")

    async def history(
        self, tenant_id: str, limit: int, *, owner_ref: str
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """The admin's ended sessions, newest first, and their pending or active ones."""
        history = await self._sessions.get_session_history(
            limit=limit, tenant_id=tenant_id, owner_ref=owner_ref
        )
        active_sessions = await self._sessions.get_active_sessions(
            tenant_id=tenant_id, owner_ref=owner_ref
        )
        return history, active_sessions

    async def activate(
        self,
        key: TenantSessionKey,
        customer_language: str,
        runtime_flow: StudioRuntimeFlow | None,
        correlation_id: Callable[[], str],
        *,
        guest_token: Optional[str] = None,
    ) -> Activation:
        """Move a pending session to active, or switch an active one's language.

        The first activation claims the session and returns its guest token;
        after that only a request presenting that token may activate it again.

        `correlation_id` is read only when the live policy is fetched, so a
        repeated activation never reads it.

        Raises:
            SessionNotFoundError: no session under the key.
            SessionTerminatedError: the session has ended.
            TenantConflictError: Studio refuses the tenant any session.
            GuestConflictError: another browser holds the session's guest token.
        """
        async with self._activation_locks.hold(key):
            return await self._activate(
                key,
                customer_language,
                runtime_flow,
                correlation_id,
                guest_token,
            )

    async def _activate(
        self,
        key: TenantSessionKey,
        customer_language: str,
        runtime_flow: StudioRuntimeFlow | None,
        correlation_id: Callable[[], str],
        guest_token: Optional[str],
    ) -> Activation:
        session = await self._sessions.get_session(key)
        if session is None:
            raise SessionNotFoundError

        if session.status == SessionStatus.TERMINATED:
            logger.warning(
                "❌ Session bereits beendet | %s",
                sanitize_log_value({"session_ref": safe_session_ref(key.session_id)}),
            )
            raise SessionTerminatedError

        # Checked under the activation lock: two first activations both pass any
        # check made before it, and the loser must not reach _reactivate.
        if not guest_token_admits(session.guest_token_hash, guest_token):
            raise GuestConflictError

        primary_language = customer_language.split("-", 1)[0].lower()
        if primary_language in {"ti", "ku", "kmr"}:
            raise UnsupportedLanguageError("Unsupported language")
        if primary_language == "so":
            if customer_language != "so" or not somali_available_for(key.tenant_id):
                raise UnsupportedLanguageError("Unsupported language")
            if session.customer_language != "so":
                content = (
                    await self._studio_content.guest_content(key.tenant_id, correlation_id())
                    if self._studio_content is not None
                    else None
                )
                if content is None or "so" not in content.guest_languages:
                    raise UnsupportedLanguageError("Somali is not enabled for this tenant")

        if session.status == SessionStatus.ACTIVE:
            return await self._reactivate(key, session, customer_language)

        if customer_language not in _SUPPORTED_CUSTOMER_LANGUAGES:
            logger.warning("⚠️ Nicht unterstützte Kundensprache angefordert")
            # Warnung, aber nicht blockieren - der TTS-Service entscheidet final

        # On this transition alone: a language change re-enters `activate_session`.
        await _check_tenant_allowed(correlation_id, key.tenant_id, runtime_flow)
        # The session may have been ended while Studio answered.
        if await self._sessions.get_session_status(key) == SessionStatus.TERMINATED:
            raise SessionTerminatedError

        claimed_token, session.guest_token_hash = claim_guest_token(guest_token)
        try:
            await self._sessions.activate_session(key, customer_language)
        except Exception:
            # An unsaved claim must not lock the guest out of their own retry.
            session.guest_token_hash = None
            raise

        logger.info(
            "✅ Session erfolgreich aktiviert | %s",
            sanitize_log_value(
                {
                    "session_ref": safe_session_ref(key.session_id),
                    "customer_language": _logged_language(customer_language),
                }
            ),
        )
        return Activation(session=session, already_active=False, guest_token=claimed_token)

    async def _reactivate(
        self, key: TenantSessionKey, session: Session, customer_language: str
    ) -> Activation:
        if session.customer_language == customer_language:
            logger.info(
                "ℹ️ Session bereits aktiv - idempotente Antwort | %s",
                sanitize_log_value({"session_ref": safe_session_ref(key.session_id)}),
            )
            return Activation(session=session, already_active=True)

        logger.info(
            "🔄 Sprache wird aktualisiert | %s",
            sanitize_log_value(
                {
                    "session_ref": safe_session_ref(key.session_id),
                    "previous_language": _logged_language(session.customer_language),
                    "new_language": _logged_language(customer_language),
                }
            ),
        )
        await self._sessions.activate_session(key, customer_language)
        updated = await self._sessions.get_session(key)
        if updated is None:
            raise RuntimeError("session disappeared during a language change")
        await self._sessions.announce_customer_language(key, customer_language)
        return Activation(session=updated, already_active=True)


async def _check_tenant_allowed(
    correlation_id: Callable[[], str], tenant_id: str, runtime_flow: StudioRuntimeFlow | None
) -> None:
    """A live read at activation: a suspended or not-ready tenant starts no session.

    Any other failure lets the activation through, as Studio being slow must not
    strand a guest whose session the employee already created.

    Raises:
        TenantConflictError: the tenant may not start a session.
    """
    # Read before the flow check, so a malformed header fails whether or not
    # Studio is configured.
    request_correlation_id = correlation_id()
    if runtime_flow is None:
        return
    try:
        await runtime_flow.reads("activation").fetch(tenant_id, request_correlation_id)
    except (StudioRuntimeV2ClientError, StudioTokenError) as error:
        code = getattr(error, "code", None)
        if code in TENANT_CONFLICT_CODES:
            raise TenantConflictError(code) from None
