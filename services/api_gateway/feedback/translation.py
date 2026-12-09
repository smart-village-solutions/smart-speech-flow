"""Ephemeral German translations of an already authorized feedback detail."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from importlib.resources import files
from threading import Lock
from typing import Literal

from langdetect import DetectorFactory, LangDetectException

from ..text_translation import TextTranslationService, TranslationError, TranslationRequest


@dataclass(frozen=True, slots=True)
class FeedbackTranslation:
    status: Literal["translated", "original_german", "unavailable"]
    source_language: str | None
    text: str | None = None


class FeedbackLanguageDetector:
    """Load language profiles once per gateway container when feedback needs them."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._factory: DetectorFactory | None = None

    def detect(self, text: str, locale: str | None) -> str | None:
        """Return the answer's primary language when detection is confident."""
        with self._lock:
            if self._factory is None:
                factory = DetectorFactory()
                factory.set_seed(0)
                factory.load_profile(str(files("langdetect").joinpath("profiles")))
                self._factory = factory
            detector = self._factory.create()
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
        # The questionnaire locale can settle ambiguous detection if it agrees.
        if locale is not None and primary == locale.lower().partition("-")[0]:
            return primary
        return None


async def translate_feedback(
    answers: dict[str, str],
    locale: str | None,
    service: TextTranslationService | None,
    detector: FeedbackLanguageDetector | None,
) -> dict[str, FeedbackTranslation]:
    """Reuse the local strict translator's queue and one deadline per detail."""
    if not answers:
        return {}
    if detector is None:
        return {key: FeedbackTranslation("unavailable", None) for key in answers}
    detected = await asyncio.to_thread(
        lambda: {key: detector.detect(text, locale) for key, text in answers.items()}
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
