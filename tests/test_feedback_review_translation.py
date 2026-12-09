"""Feedback translation uses detected answer language and keeps failures local."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from services.api_gateway.feedback.translation import FeedbackLanguageDetector, translate_feedback
from services.api_gateway.text_translation import unavailable


async def test_translates_the_answer_language_and_keeps_german_original() -> None:
    service = SimpleNamespace(
        config=SimpleNamespace(internal_token="local-fixture"),
        validate=Mock(),
        translate_local=AsyncMock(return_value=["Die Übersetzung war verständlich."]),
    )
    answers = {
        "arabic": "كانت الترجمة واضحة. أتمنى أن أتمكن من قراءة الرسالة مرة أخرى قبل الرد.",
        "german": "Die Übersetzung war verständlich. Ich konnte die Nachricht gut lesen.",
    }
    result = await translate_feedback(answers, "en", service, FeedbackLanguageDetector())

    assert result["arabic"].status == "translated"
    assert result["arabic"].source_language == "ar"
    assert result["arabic"].text == "Die Übersetzung war verständlich."
    assert result["german"].status == "original_german"
    assert result["german"].text is None
    service.translate_local.assert_awaited_once()
    request = service.translate_local.await_args.args[0]
    assert request.source_lang == "ar"
    assert request.target_lang == "de"
    assert request.text == [answers["arabic"]]


async def test_ambiguous_language_or_an_outage_only_affects_the_translation() -> None:
    service = SimpleNamespace(
        config=SimpleNamespace(internal_token="local-fixture"),
        validate=Mock(),
        translate_local=AsyncMock(side_effect=unavailable()),
    )
    result = await translate_feedback(
        {"en": "It would be helpful to show the translated message for longer.", "blank": "123"},
        None,
        service,
        FeedbackLanguageDetector(),
    )
    assert result["en"].status == "unavailable"
    assert result["en"].source_language == "en"
    assert result["blank"].status == "unavailable"
    assert result["blank"].source_language is None
    service.translate_local.assert_awaited_once()
