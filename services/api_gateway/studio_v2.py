"""Studio contract v2: a strict storage policy and lenient content.

The policy decides persistence and consent, so any error in it fails the read.
Content only replaces bundled copy, so an invalid section is logged and dropped
on its own, and the browser falls back for that section alone.
"""

from __future__ import annotations

import hmac
import logging
from collections.abc import Mapping
from typing import Annotated, Any, Literal, Self
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    ValidationInfo,
    ValidatorFunctionWrapHandler,
    WrapValidator,
    model_validator,
)

from .studio_legal import LegalTexts
from .studio_v1 import is_safe_https_url

logger = logging.getLogger(__name__)

CONTRACT_VERSION_PATTERN = r"^2[.](0|[1-9][0-9]*)$"
REVISION_PATTERN = r"^sha256:[0-9a-f]{64}$"
MAX_RETENTION_HOURS = 8760
LOCALE_PATTERN = r"^[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*$"
QUESTION_ID_PATTERN = r"^[A-Za-z][A-Za-z0-9]*$"


def _https_url(value: str) -> str:
    if len(value) > 2048 or not is_safe_https_url(value):
        raise ValueError("URL must be an absolute HTTPS URL")
    return value


def _known_time_zone(value: str) -> str:
    # Only zones this gateway knows reach the browser; Debian 13 images lack the
    # legacy aliases (Europe/Kiev), so an alias falls back to the browser's zone.
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError) as error:
        raise ValueError("timeZone must be an IANA time zone") from error
    return value


def _log_dropped(section: str, error: ValidationError) -> None:
    # Locations only: str(error) would copy Studio content into the log.
    locations = ", ".join(
        ".".join(str(part) for part in detail["loc"]) or "<root>"
        for detail in error.errors(include_url=False, include_input=False)
    )
    logger.warning("Studio content dropped: %s (invalid at %s)", section, locations)


def _none_when_invalid(
    value: Any, handler: ValidatorFunctionWrapHandler, info: ValidationInfo
) -> Any:
    try:
        return handler(value)
    except ValidationError as error:
        section = (info.context or {}).get("section", "content")
        _log_dropped(f"{section}.{info.field_name}", error)
        return None


def _validate_or_none[M: BaseModel](model: type[M], raw: object, section: str) -> M | None:
    try:
        return model.model_validate(raw, context={"section": section})
    except ValidationError as error:
        _log_dropped(section, error)
        return None


Text = Annotated[str, StringConstraints(min_length=1, max_length=500)]
Html = Annotated[str, StringConstraints(min_length=1, max_length=65_536)]
Locale = Annotated[str, StringConstraints(max_length=35, pattern=LOCALE_PATTERN)]
HttpsUrl = Annotated[str, AfterValidator(_https_url)]
TimeZone = Annotated[
    str, StringConstraints(min_length=1, max_length=100), AfterValidator(_known_time_zone)
]


class StudioContractError(ValueError):
    """A v2 body SSF must not use; `reason` completes the client's error code."""

    def __init__(self, reason: Literal["response_invalid", "tenant_mismatch"]) -> None:
        super().__init__(reason)
        self.reason = reason


class _StudioModel(BaseModel):
    # Unknown fields are ignored: a 2.x minor version only adds optional ones.
    model_config = ConfigDict(extra="ignore", frozen=True, strict=True, populate_by_name=True)


class Media(_StudioModel):
    url: HttpsUrl
    alternative_text: str = Field(alias="alternativeText", max_length=500)


LenientMedia = Annotated[Media | None, WrapValidator(_none_when_invalid)]


class Branding(_StudioModel):
    logo: LenientMedia = None
    icon: LenientMedia = None


class _Question(_StudioModel):
    id: str = Field(max_length=64, pattern=QUESTION_ID_PATTERN)
    headline: Text | None = None
    question: Text
    required: bool = False


class _RangeQuestion(_Question):
    min: int
    max: int

    @model_validator(mode="after")
    def _min_below_max(self) -> Self:
        if self.min >= self.max:
            raise ValueError("min must be less than max")
        return self


class RatingQuestion(_RangeQuestion):
    type: Literal["rating"]
    # Zero stars cannot be told apart from no answer.
    min: int = Field(ge=1, le=9)
    max: int = Field(ge=1, le=10)


class ScaleQuestion(_RangeQuestion):
    type: Literal["scale"]
    min: int = Field(ge=0, le=9)
    max: int = Field(ge=1, le=10)
    min_label: Text | None = Field(default=None, alias="minLabel")
    max_label: Text | None = Field(default=None, alias="maxLabel")


class LongTextQuestion(_Question):
    type: Literal["longText"]
    placeholder: Text | None = None
    max_length: int = Field(default=4000, alias="maxLength", ge=1, le=4000)


FeedbackQuestion = Annotated[
    RatingQuestion | ScaleQuestion | LongTextQuestion, Field(discriminator="type")
]


class FeedbackForm(_StudioModel):
    headline: Text
    questions: tuple[FeedbackQuestion, ...] = Field(min_length=1, max_length=20, strict=False)
    notice_html: Html = Field(alias="noticeHtml")
    button: Text

    @model_validator(mode="after")
    def _unique_question_ids(self) -> Self:
        ids = [question.id for question in self.questions]
        if len(ids) != len(set(ids)):
            raise ValueError("question ids must be unique")
        return self


LenientFeedbackForm = Annotated[FeedbackForm | None, WrapValidator(_none_when_invalid)]
LenientText = Annotated[Text | None, WrapValidator(_none_when_invalid)]


class LoadLabels(_StudioModel):
    headline: Text
    green: Text
    yellow: Text
    red: Text


class DashboardTexts(_StudioModel):
    headline: Text
    explanation_html: Html = Field(alias="explanationHtml")
    call_to_action: Text = Field(alias="callToAction")
    load: LoadLabels


class NewConversationTexts(_StudioModel):
    headline: Text
    description_html: Html = Field(alias="descriptionHtml")


class StaffContent(_StudioModel):
    locale: Locale
    dashboard: DashboardTexts
    new_conversation: NewConversationTexts = Field(alias="newConversation")
    end_confirmation: LenientText = Field(default=None, alias="endConfirmation")
    end_feedback_invitation: LenientText = Field(default=None, alias="endFeedbackInvitation")
    feedback: LenientFeedbackForm = None


class GuestLanguageContent(_StudioModel):
    locale: Locale
    native_name: Text = Field(alias="nativeName")
    staff_name: Text = Field(alias="staffName")
    icon: LenientMedia = None
    explanation_html: Html = Field(alias="explanationHtml")
    end_confirmation: LenientText = Field(default=None, alias="endConfirmation")
    end_feedback_invitation: LenientText = Field(default=None, alias="endFeedbackInvitation")
    # Not lenient: the spec drops the whole language for an invalid form.
    feedback: FeedbackForm | None = None

    @model_validator(mode="before")
    @classmethod
    def _lift_guest_texts(cls, data: Any) -> Any:
        return _lift(data, "guest", ("explanationHtml", "endConfirmation", "endFeedbackInvitation"))


class LegalLinks(_StudioModel):
    imprint_url: HttpsUrl = Field(alias="imprintUrl")
    privacy_policy_url: HttpsUrl = Field(alias="privacyPolicyUrl")
    accessibility_statement_url: HttpsUrl | None = Field(alias="accessibilityStatementUrl")


class StartpageTexts(_StudioModel):
    enter_code: Text = Field(alias="enterCode")
    send: Text
    login: Text


class LoginTexts(_StudioModel):
    headline: Text
    description_html: Html = Field(alias="descriptionHtml")


class InstallationContent(_StudioModel):
    configuration_revision: str = Field(alias="configurationRevision", pattern=REVISION_PATTERN)
    branding: Branding
    legal: LegalLinks
    locale: Locale
    startpage: StartpageTexts
    login: LoginTexts
    feedback: LenientFeedbackForm = None

    @model_validator(mode="before")
    @classmethod
    def _lift_localization(cls, data: Any) -> Any:
        lifted = _lift(data, "localization", ("locale", "startpage", "login", "feedback"))
        if isinstance(lifted, dict):
            lifted["branding"] = _branding_body(lifted.get("branding"))
        return lifted


class RecordingTexts(_StudioModel):
    """One language's consent texts (spec §6, D9); German may be listed too."""

    locale: Locale
    consent_html: Html = Field(alias="consentHtml")
    resume_prompt_html: Html = Field(alias="resumePromptHtml")


class RecordingPolicy(_StudioModel):
    """The tenant's `recording` block (spec §14), as Studio sends it (contract #612)."""

    enabled: bool
    passphrase_file_enabled: bool = Field(default=False, alias="passphraseFileEnabled", strict=True)
    legal_basis: Literal["consent", "statutory"] = Field(alias="legalBasis")
    signature: Literal["off", "optional", "required"]
    id_check: Literal["off", "optional", "required"] = Field(alias="idCheck")
    retention_hours: int = Field(alias="retentionHours", ge=1, le=MAX_RETENTION_HOURS)
    verification_required: bool = Field(alias="verificationRequired")
    recovery_mode: Literal["standard", "enhanced"] = Field(alias="recoveryMode")
    timestamp_authority_url: HttpsUrl = Field(alias="timestampAuthorityUrl")
    audit_retention_hours: int = Field(alias="auditRetentionHours", ge=1)
    texts: tuple[RecordingTexts, ...] = Field(default=(), max_length=40, strict=False)
    # Not part of the block: the read's revision, which versions Studio's texts.
    configuration_revision: str = ""
    legal_texts: LegalTexts | None = None

    @model_validator(mode="after")
    def _audit_outlives_archive(self) -> Self:
        if self.audit_retention_hours < self.retention_hours:
            raise ValueError("auditRetentionHours is at least retentionHours")
        return self


class RuntimePolicy(_StudioModel):
    contract_version: str
    configuration_revision: str
    tenant_id: str
    # None while Studio sends no valid block: recording is then unavailable.
    recording: RecordingPolicy | None = None


class RuntimeContent(_StudioModel):
    # Display-only and lenient: neither may refuse persistence.
    display_name: str | None
    time_zone: str | None
    branding: Branding
    staff: StaffContent | None
    guest_languages: tuple[GuestLanguageContent, ...]
    invalid_guest_languages: int = 0
    legal_texts: LegalTexts | None = None


class RuntimeRead(_StudioModel):
    policy: RuntimePolicy
    content: RuntimeContent


class _Versioned(_StudioModel):
    contract_version: str = Field(alias="contractVersion", pattern=CONTRACT_VERSION_PATTERN)


class _TenantId(_StudioModel):
    id: str = Field(min_length=1, max_length=128)


class _TenantTexts(_StudioModel):
    display_name: Annotated[
        Annotated[str, StringConstraints(min_length=1, max_length=200)] | None,
        WrapValidator(_none_when_invalid),
    ] = Field(default=None, alias="displayName")
    time_zone: Annotated[TimeZone | None, WrapValidator(_none_when_invalid)] = Field(
        default=None, alias="timeZone"
    )


class _PolicyView(_Versioned):
    # `conversationContentStorage` and `storageQuestionHtml` belonged to the
    # retired `ask` mode (spec §5.4); Studio may still send them, and SSF ignores them.
    configuration_revision: str = Field(alias="configurationRevision", pattern=REVISION_PATTERN)
    tenant: _TenantId


def _lift(data: Any, block: str, keys: tuple[str, ...]) -> Any:
    """Move `keys` up from the nested `block`; same-named keys outside it never count."""
    if not isinstance(data, Mapping):
        return data
    lifted = {key: value for key, value in data.items() if key != block and key not in keys}
    nested = data.get(block)
    if isinstance(nested, Mapping):
        lifted.update({key: nested[key] for key in keys if key in nested})
    return lifted


def _branding_body(raw: object) -> object:
    if isinstance(raw, Mapping):
        return raw
    logger.warning("Studio content dropped: branding (not an object)")
    return {}


def _guest_languages(raw: object) -> tuple[tuple[GuestLanguageContent, ...], int]:
    if not isinstance(raw, list):
        logger.warning("Studio content dropped: guestLanguages (not a list)")
        return (), 0
    languages = []
    for index, item in enumerate(raw):
        language = _validate_or_none(GuestLanguageContent, item, f"guestLanguages.{index}")
        if language is not None:
            languages.append(language)
    return tuple(languages), len(raw) - len(languages)


def _recording_policy(raw: object, revision: str) -> RecordingPolicy | None:
    """Fail closed for recording alone: a bad block must not refuse the conversation."""
    if raw is None:
        return None
    policy = _validate_or_none(RecordingPolicy, raw, "recording")
    if policy is None:
        return None
    return policy.model_copy(update={"configuration_revision": revision})


def parse_runtime_configuration_v2(body: object, *, expected_tenant_id: str) -> RuntimeRead:
    """Validate the policy strictly and keep every content section that is valid.

    Raises:
        StudioContractError: the policy is invalid or names another tenant.
    """
    if not isinstance(body, Mapping):
        raise StudioContractError("response_invalid")
    try:
        view = _PolicyView.model_validate(dict(body))
    except ValidationError:
        raise StudioContractError("response_invalid") from None
    # Studio's tenant id is not guaranteed ASCII, and compare_digest raises on non-ASCII str.
    if not hmac.compare_digest(view.tenant.id.encode(), expected_tenant_id.encode()):
        raise StudioContractError("tenant_mismatch")
    tenant = _TenantTexts.model_validate(body["tenant"], context={"section": "tenant"})
    branding = Branding.model_validate(
        _branding_body(body.get("branding")), context={"section": "branding"}
    )
    legal = (
        _validate_or_none(LegalTexts, body.get("legalTexts"), "legalTexts")
        if body.get("legalTexts") is not None
        else None
    )
    recording = _recording_policy(body.get("recording"), view.configuration_revision)
    if recording is not None:
        recording = recording.model_copy(update={"legal_texts": legal})
    guest_languages, invalid_guest_languages = _guest_languages(body.get("guestLanguages"))
    return RuntimeRead(
        policy=RuntimePolicy(
            contract_version=view.contract_version,
            configuration_revision=view.configuration_revision,
            tenant_id=view.tenant.id,
            recording=recording,
        ),
        content=RuntimeContent(
            display_name=tenant.display_name,
            time_zone=tenant.time_zone,
            branding=branding,
            staff=_validate_or_none(StaffContent, body.get("staff"), "staff"),
            guest_languages=guest_languages,
            invalid_guest_languages=invalid_guest_languages,
            legal_texts=legal,
        ),
    )


def parse_installation_content_v2(body: object) -> InstallationContent:
    """Validate installation content; only branding media and the form are lenient.

    Raises:
        StudioContractError: the version, revision, legal links or texts are invalid.
    """
    if not isinstance(body, Mapping):
        raise StudioContractError("response_invalid")
    try:
        _Versioned.model_validate(dict(body))
        return InstallationContent.model_validate(dict(body), context={"section": "installation"})
    except ValidationError:
        raise StudioContractError("response_invalid") from None
