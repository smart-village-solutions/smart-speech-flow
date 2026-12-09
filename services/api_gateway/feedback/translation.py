"""Ephemeral German translations of an already authorized feedback detail."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from threading import Lock
from typing import Literal

from langdetect import DetectorFactory, LangDetectException  # type: ignore[import-untyped]

from ..text_translation import TextTranslationService, TranslationError, TranslationRequest


@dataclass(frozen=True, slots=True)
class FeedbackTranslation:
    status: Literal["translated", "original_german", "unavailable"]
    source_language: str | None
    text: str | None = None


_PROFILES_LOCK = Lock()


@cache
def _language_profiles() -> DetectorFactory:
    factory = DetectorFactory()
    factory.set_seed(0)
    factory.load_profile(str(files("langdetect").joinpath("profiles")))
    return factory


def _detect_language(text: str, locale: str | None) -> str | None:
    with _PROFILES_LOCK:
        detector = _language_profiles().create()
    detector.append(text)
    try:
        best = detector.get_probabilities()[0]
    except (LangDetectException, IndexError):
        return None
    detected = best.lang
    if not isinstance(detected, str):
        return None
    primary = detected.partition("-")[0]
    if best.prob >= 0.9:
        return primary
    if locale is not None:
        # Only use locale to settle an ambiguous detection that included it.
        fallback = locale.lower().partition("-")[0]
        if primary == fallback:
            return fallback
    return None


async def translate_feedback(
    answers: dict[str, str], locale: str | None, service: TextTranslationService | None
) -> dict[str, FeedbackTranslation]:
    """Reuse the local strict translator's queue and one deadline per detail."""
    if not answers:
        return {}
    detected = await asyncio.to_thread(
        lambda: {key: _detect_language(text, locale) for key, text in answers.items()}
    )
    deadline = time.monotonic() + 8
    results: dict[str, FeedbackTranslation] = {}
    for key, text in answers.items():
        language = detected[key]
        if language == "de":
            results[key] = FeedbackTranslation("original_german", language)
            continue
        if language is None or service is None or not service.config.internal_token:
            results[key] = FeedbackTranslation("unavailable", language)
            continue
        payload = TranslationRequest(text=[text], source_lang=language, target_lang="de")
        try:
            service.validate(payload)
            translated = await service.translate_local(payload, deadline)
        except TranslationError:
            results[key] = FeedbackTranslation("unavailable", language)
        else:
            results[key] = FeedbackTranslation("translated", language, translated[0])
    return results
