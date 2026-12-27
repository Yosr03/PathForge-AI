from unittest.mock import AsyncMock

import httpx
import pytest

from app.services.llm_async_service import (
    AsyncLLMService,
    is_french_query,
    prepare_retrieval_query,
)


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("Quel metier correspond a mon profil ?", True),
        ("Je ma\u00eetrise Python et SQL.", True),
        ("Which occupation suits my profile?", False),
        ("Python SQL", False),
    ],
)
def test_language_detection(question, expected):
    assert is_french_query(question) is expected


@pytest.mark.asyncio
async def test_english_query_is_unchanged():
    service = AsyncMock()

    result = await prepare_retrieval_query(
        "Which occupation suits my profile?", service
    )

    assert result[0] == "Which occupation suits my profile?"
    assert result[1] == 0
    assert result[2] == "not_needed"
    service.translate_for_retrieval.assert_not_called()


@pytest.mark.asyncio
async def test_french_translation():
    service = AsyncMock()
    service.translate_for_retrieval.return_value = "I use Python."

    original = "J'utilise Python et je cherche un metier."

    result = await prepare_retrieval_query(original, service)

    assert result[0] == "I use Python."
    assert result[2] == "translated"
    service.translate_for_retrieval.assert_awaited_once_with(original)


@pytest.mark.asyncio
async def test_fallback_preserves_query():
    service = AsyncMock()
    service.translate_for_retrieval.return_value = None

    original = "Quel metier pour mon profil ?"

    result = await prepare_retrieval_query(original, service)

    assert result[0] == original
    assert result[2] == "fallback"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status", "body", "expected"),
    [
        (
            200,
            {"done": True, "response": "I work with data."},
            "I work with data.",
        ),
        (
            200,
            {"done": True, "done_reason": "length", "response": "Partial"},
            None,
        ),
        (200, {"done": True, "response": ""}, None),
        (500, {"error": "Unavailable"}, None),
    ],
)
async def test_ollama_translation_response(status, body, expected):
    service = AsyncLLMService(transport=httpx.MockTransport(_unexpected_request))

    try:
        await service._client.aclose()

        service._client = httpx.AsyncClient(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(status, json=body)
            )
        )

        result = await service.translate_for_retrieval("Je travaille avec des donnees.")

        assert result == expected

    finally:
        await service.close()


def _unexpected_request(request):
    raise AssertionError(f"Unexpected external HTTP request: {request.url}")
