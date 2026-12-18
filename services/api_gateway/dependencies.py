"""The gateway's composition root.

Each app instance owns one `GatewayDependencies`, built by its lifespan and
kept at `app.state.dependencies`. Route handlers reach a collaborator only
through the provider below, so a test replaces it per app with
`app.dependency_overrides` instead of mutating module state. See "Dependency
ownership" in openspec/changes/archive/2026-09-28-refactor-api-gateway-boundaries/design.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import TYPE_CHECKING, Any

from starlette.requests import HTTPConnection

if TYPE_CHECKING:
    from prometheus_client import CollectorRegistry, Counter

    from .audio_storage import AudioStorageMetrics, AudioStore
    from .auth import OidcKeyCache
    from .circuit_breaker_client import CircuitBreakerServiceClient
    from .conversation_service import ConversationService
    from .feedback.translation import FeedbackLanguageDetector
    from .pipeline_admission import PipelineAdmission
    from .pipeline_logic import SpeechPipeline
    from .quality_telemetry import QualityTelemetry
    from .realtime_ticket import RealtimeTicketStore
    from .recording.retention.metrics import RetentionWorkerMetrics
    from .recording.revocation import RevocationMetrics
    from .service_health import ServiceHealthManager
    from .session_lifecycle import SessionLifecycleService
    from .session_manager import TenantSessionManager
    from .session_pseudonym import SessionPseudonymizer
    from .studio_content_service import StudioContentService
    from .studio_login_directory import StudioLoginDirectoryService
    from .studio_runtime_flow import StudioRuntimeFlow
    from .studio_runtime_token import StudioRuntimeTokenProvider
    from .text_translation import TextTranslationMetrics, TextTranslationService
    from .translation_refiner import BaseTranslationRefiner
    from .websocket import WebSocketManager
    from .websocket_monitor import WebSocketMetrics, WebSocketMonitor
    from .websocket_polling_routes import TenantPollingStore


class GatewayDependenciesUnavailable(RuntimeError):
    """A request reached an app whose lifespan has not built its container."""


@dataclass(slots=True)
class GatewayDependencies:
    """Every request-facing collaborator of one gateway app instance."""

    prometheus_registry: CollectorRegistry
    pseudonymizer: SessionPseudonymizer
    # The directory every audio write, read and deletion of this app uses.
    audio_store: AudioStore
    session_manager: TenantSessionManager
    realtime_tickets: RealtimeTicketStore
    polling_store: TenantPollingStore
    websocket_manager: WebSocketManager
    conversation_service: ConversationService
    session_lifecycle: SessionLifecycleService
    # None when Studio is unconfigured; each consumer maps that to its own
    # fail-closed answer.
    studio_runtime_flow: StudioRuntimeFlow | None
    login_directory: StudioLoginDirectoryService | None
    # Shared by every Studio client, so concurrent reads make one token request.
    studio_token_provider: StudioRuntimeTokenProvider | None
    # Studio display content for the browser routes; never the storage mode.
    studio_content: StudioContentService
    # How long after a conversation ends its guest may still read content and give feedback.
    guest_grace_window: timedelta
    # The breakers, their health polling and the degradation mode derived
    # from them; the speech pipeline calls through the same breakers.
    service_health: ServiceHealthManager
    circuit_breaker_client: CircuitBreakerServiceClient
    speech_pipeline: SpeechPipeline
    websocket_monitor: WebSocketMonitor
    oidc_key_cache: OidcKeyCache
    text_translation: TextTranslationService | None = None
    pipeline_admission: PipelineAdmission | None = None
    quality_telemetry: QualityTelemetry | None = None
    quality_telemetry_exporter: Any = None
    feedback_repository: Any = None
    feedback_maintenance_repository: Any = None
    feedback_read_repository: Any = None
    feedback_service: Any = None
    feedback_read_service: Any = None
    feedback_language_detector: FeedbackLanguageDetector | None = None
    feedback_maintenance: Any = None
    # Recording mode (#614); None until its database and secrets are wired.
    recording_organisation_keys: Any = None
    recording_access_transfer: Any = None
    recording_repository: Any = None
    recording_secrets: Any = None
    recording_keys: Any = None
    recording_ceremony: Any = None
    # Supervisors' retention decisions (#618).
    recording_retention: Any = None
    # Where each conversation's recording state lives; always built, used once wired.
    recording_state_store: Any = None
    recording_sessions: Any = None
    # The archive behind recording (#615), wired with it when a store is configured.
    recording_archive: Any = None
    recording_spools: Any = None
    recording_archive_client: Any = None
    recording_stamper: Any = None
    # The employee's own archive (#616), wired with the archive.
    recording_archive_access: Any = None
    # Verification by assigned reviewers (#619), wired with the archive.
    recording_verifications: Any = None
    recording_decision_stamper: Any = None
    # The nightly revocation check (#619): (check, runs, writer tenants), wired with the archive.
    recording_revocation: Any = None
    revocation_metrics: Any = None
    # Exceptional access through custodian approval (#617a), wired with the keys.
    recording_recovery_requests: Any = None
    # Employee key recovery's re-enrolment (#617b), wired with the keys.
    recording_reenrolment: Any = None
    recording_key_confirmations: Any = None
    recording_resharing: Any = None
    # Leavers (#617d), wired with the keys.
    recording_leavers: Any = None
    # The archive sites' retention workers, as the gateway exports them (#618).
    retention_worker_metrics: Any = None


def build_gateway_dependencies(
    *,
    prometheus_registry: CollectorRegistry,
    redis: Any = None,
    redis_namespace: str = "ssf",
    studio_runtime_flow: StudioRuntimeFlow | None = None,
    studio_token_provider: StudioRuntimeTokenProvider | None = None,
    studio_content: StudioContentService | None = None,
    polling_messages_dropped: Counter | None = None,
    websocket_metrics: WebSocketMetrics | None = None,
    translation_refiner: BaseTranslationRefiner,
    pipeline_admission: PipelineAdmission | None = None,
    quality_telemetry: QualityTelemetry | None = None,
    quality_telemetry_exporter: Any = None,
    audio_store: AudioStore | None = None,
    audio_storage_metrics: AudioStorageMetrics | None = None,
    retention_worker_metrics: RetentionWorkerMetrics | None = None,
    revocation_metrics: RevocationMetrics | None = None,
    text_translation_metrics: TextTranslationMetrics | None = None,
) -> GatewayDependencies:
    """Construct one app's collaborators.

    `redis` is the verified connection in production, shared by the session
    store and the realtime tickets; without one both live in process memory,
    as local development always has. `studio_runtime_flow` and the persistence
    gate built on it come from the lifespan; None means Studio is unconfigured,
    and a None gate refuses every write of conversation content.
    `studio_token_provider` is the lifespan's one provider; the login directory
    takes its tokens from it, and None leaves the directory unconfigured.
    `studio_content` is the lifespan's content service; without one the
    container serves whatever `studio_runtime_flow` reads and no installation
    content. The refiner,
    the admission gate and quality telemetry come from the lifespan too, which
    builds them first; None leaves the pipeline unbounded and emits no rows.
    Without an `audio_store` the app stores audio under SSF_AUDIO_BASE_DIR as
    it is set when this runs, counting into `audio_storage_metrics`. The app's
    series (`polling_messages_dropped`, `websocket_metrics`,
    `audio_storage_metrics`, `retention_worker_metrics`) come from create_app(); without them this
    container counts into a registry of its own that no /metrics serves.
    """
    # Imported here: every module below imports its provider from this one.
    from prometheus_client import CollectorRegistry

    from .audio_processing import WavAudioValidator
    from .audio_storage import AudioStore
    from .auth import OidcKeyCache
    from .circuit_breaker_client import CircuitBreakerServiceClient
    from .conversation_service import ConversationService
    from .conversation_usage import ConversationUsage
    from .feedback.service import configured_grace_window
    from .feedback.translation import FeedbackLanguageDetector
    from .pipeline_logic import SpeechPipeline
    from .realtime_ticket import (
        MemoryRealtimeTicketBackend,
        RealtimeTicketStore,
        RedisRealtimeTicketBackend,
    )
    from .recording.retention.metrics import RetentionWorkerMetrics
    from .recording.revocation import RevocationMetrics
    from .recording.session_store import MemoryRecordingStateStore, RedisRecordingStateStore
    from .service_health import ServiceHealthManager
    from .session_lifecycle import SessionLifecycleService
    from .session_manager import TenantSessionManager
    from .session_pseudonym import SessionPseudonymizer
    from .session_store import MemoryTenantSessionStore, RedisTenantSessionStore
    from .speech_services import HttpSpeechServices
    from .studio_content import StudioContentCache
    from .studio_content_metrics import StudioContentMetrics
    from .studio_content_service import StudioContentService
    from .studio_login_directory import login_directory_from_environment
    from .text_translation import TextTranslationConfig, TextTranslationService
    from .websocket import WebSocketManager
    from .websocket_monitor import WebSocketMetrics, WebSocketMonitor
    from .websocket_polling_routes import TenantPollingStore

    realtime_tickets = RealtimeTicketStore(
        RedisRealtimeTicketBackend(redis) if redis is not None else MemoryRealtimeTicketBackend(),
        namespace=redis_namespace,
    )
    polling_store = TenantPollingStore(messages_dropped=polling_messages_dropped)
    if audio_store is None:
        audio_store = AudioStore.from_environment(audio_storage_metrics)
    # One per app, shared by everything that logs a session reference: with
    # no configured key every pseudonymizer draws its own, and two would stop
    # correlating.
    pseudonymizer = SessionPseudonymizer.from_environment()
    websocket_monitor = WebSocketMonitor(
        websocket_metrics or WebSocketMetrics(CollectorRegistry()), pseudonymizer
    )
    session_manager = TenantSessionManager(
        store=(
            RedisTenantSessionStore(redis, namespace=redis_namespace)
            if redis is not None
            else MemoryTenantSessionStore()
        ),
        audio_store=audio_store,
        realtime_tickets=realtime_tickets,
        polling_store=polling_store,
        pseudonymizer=pseudonymizer,
        usage=ConversationUsage.from_environment(),
    )
    websocket_manager = WebSocketManager(session_manager, polling_store, monitor=websocket_monitor)
    if studio_content is None:
        studio_content = StudioContentService(
            StudioContentCache(),
            runtime=studio_runtime_flow.client if studio_runtime_flow is not None else None,
            installation=None,
            metrics=StudioContentMetrics(CollectorRegistry()),
        )
    service_health = ServiceHealthManager()
    try:
        text_translation = TextTranslationService(
            service_health.circuit_breakers["translation"],
            TextTranslationConfig.from_environment(),
            background_busy=(
                (lambda: pipeline_admission.background_busy)
                if pipeline_admission is not None
                else None
            ),
            metrics=text_translation_metrics,
        )
    except ValueError:
        # Invalid optional laboratory configuration must fail closed without
        # taking down the conversation gateway.
        text_translation = None
    speech_pipeline = SpeechPipeline(
        speech=HttpSpeechServices(service_health.circuit_breakers),
        refiner=translation_refiner,
        validator=WavAudioValidator(),
    )
    return GatewayDependencies(
        prometheus_registry=prometheus_registry,
        pseudonymizer=pseudonymizer,
        audio_store=audio_store,
        session_manager=session_manager,
        realtime_tickets=realtime_tickets,
        polling_store=polling_store,
        websocket_manager=websocket_manager,
        conversation_service=ConversationService(
            session_manager,
            pipeline=speech_pipeline,
            audio_store=audio_store,
            admission=pipeline_admission,
            quality_telemetry=quality_telemetry,
            websocket_manager=websocket_manager,
        ),
        session_lifecycle=SessionLifecycleService(session_manager, studio_content=studio_content),
        studio_runtime_flow=studio_runtime_flow,
        login_directory=login_directory_from_environment(studio_token_provider),
        studio_token_provider=studio_token_provider,
        studio_content=studio_content,
        guest_grace_window=configured_grace_window(),
        service_health=service_health,
        circuit_breaker_client=CircuitBreakerServiceClient(service_health),
        speech_pipeline=speech_pipeline,
        websocket_monitor=websocket_monitor,
        # Empty until the first bearer token, as in a new process.
        oidc_key_cache=OidcKeyCache(),
        text_translation=text_translation,
        feedback_language_detector=FeedbackLanguageDetector(),
        pipeline_admission=pipeline_admission,
        quality_telemetry=quality_telemetry,
        quality_telemetry_exporter=quality_telemetry_exporter,
        recording_state_store=(
            RedisRecordingStateStore(redis, namespace=redis_namespace)
            if redis is not None
            else MemoryRecordingStateStore()
        ),
        retention_worker_metrics=(
            retention_worker_metrics or RetentionWorkerMetrics(CollectorRegistry())
        ),
        revocation_metrics=revocation_metrics or RevocationMetrics(CollectorRegistry()),
    )


def _container(connection: HTTPConnection) -> GatewayDependencies:
    container = getattr(connection.app.state, "dependencies", None)
    if not isinstance(container, GatewayDependencies):
        raise GatewayDependenciesUnavailable("gateway dependencies are not built")
    return container


def optional_container(connection: Any) -> GatewayDependencies | None:
    """The container, or None for a mock request or an app before its lifespan."""
    app = getattr(connection, "app", None)
    container = getattr(getattr(app, "state", None), "dependencies", None)
    return container if isinstance(container, GatewayDependencies) else None


def get_session_manager(connection: HTTPConnection) -> TenantSessionManager:
    return _container(connection).session_manager


def get_realtime_ticket_store(connection: HTTPConnection) -> RealtimeTicketStore:
    return _container(connection).realtime_tickets


def get_polling_store(connection: HTTPConnection) -> TenantPollingStore:
    return _container(connection).polling_store


def get_websocket_manager(connection: HTTPConnection) -> WebSocketManager:
    return _container(connection).websocket_manager


def get_conversation_service(connection: HTTPConnection) -> ConversationService:
    return _container(connection).conversation_service


def get_session_lifecycle(connection: HTTPConnection) -> SessionLifecycleService:
    return _container(connection).session_lifecycle


def get_studio_runtime_flow(connection: HTTPConnection) -> StudioRuntimeFlow | None:
    return _container(connection).studio_runtime_flow


def get_login_directory(connection: HTTPConnection) -> StudioLoginDirectoryService | None:
    return _container(connection).login_directory


def get_studio_content(connection: HTTPConnection) -> StudioContentService:
    return _container(connection).studio_content


def get_guest_grace_window(connection: HTTPConnection) -> timedelta:
    return _container(connection).guest_grace_window


def get_service_health_manager(connection: HTTPConnection) -> ServiceHealthManager:
    return _container(connection).service_health


def get_circuit_breaker_client(connection: HTTPConnection) -> CircuitBreakerServiceClient:
    return _container(connection).circuit_breaker_client


def get_connection_monitor(connection: HTTPConnection) -> WebSocketMonitor:
    return _container(connection).websocket_monitor


def get_prometheus_registry(connection: HTTPConnection) -> CollectorRegistry:
    return _container(connection).prometheus_registry


def get_oidc_key_cache(connection: HTTPConnection) -> OidcKeyCache:
    return _container(connection).oidc_key_cache


def get_quality_telemetry(connection: HTTPConnection) -> QualityTelemetry | None:
    return _container(connection).quality_telemetry


def get_text_translation_service(connection: HTTPConnection) -> TextTranslationService | None:
    container = optional_container(connection)
    return container.text_translation if container is not None else None


def get_feedback_language_detector(connection: HTTPConnection) -> FeedbackLanguageDetector | None:
    container = optional_container(connection)
    return container.feedback_language_detector if container is not None else None
