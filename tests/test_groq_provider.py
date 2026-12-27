import json

import httpx
import pytest

from app.services.llm_async_service import AsyncLLMService

DOCUMENTS = [
    {
        "title": "data analyst",
        "text": "Data analysts analyze data and create visualizations.",
    }
]


def event(data):
    return "data: " + json.dumps(data) + "\n\n"


@pytest.mark.asyncio
async def test_groq_real_stream_contract(monkeypatch):
    monkeypatch.setenv("GROQ_MODEL", "openai/gpt-oss-20b")

    def handler(request):
        assert request.headers["Authorization"] == "Bearer fake-test-key"
        assert str(request.url).endswith("/chat/completions")

        payload = json.loads(request.content)

        assert payload["model"] == "openai/gpt-oss-20b"
        assert payload["stream"] is True
        assert payload["include_reasoning"] is False
        assert "data analyst" in payload["messages"][0]["content"]

        body = event({"choices": [{"delta": {"reasoning": "ignored"}}]})
        body += event({"choices": [{"delta": {"content": "Analyste "}}]})
        body += event({"choices": [{"delta": {"content": "de donnees [1]."}}]})
        body += event(
            {
                "choices": [{"delta": {}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 20, "completion_tokens": 10},
            }
        )
        body += "data: [DONE]\n\n"

        return httpx.Response(
            200,
            text=body,
            headers={"content-type": "text/event-stream"},
        )

    service = AsyncLLMService(
        provider="groq",
        api_key="fake-test-key",
        transport=httpx.MockTransport(handler),
    )

    try:
        items = [item async for item in service.stream("Quel metier ?", DOCUMENTS)]

        assert [item["event"] for item in items] == ["token", "token", "done"]
        assert items[-1]["data"]["provider"] == "groq"
        assert items[-1]["data"]["eval_count"] == 10
        assert items[-1]["data"]["ttft_ms"] is not None
        assert items[-1]["data"]["ollama_timings_ms"]["load"] is None
    finally:
        await service.close()


@pytest.mark.asyncio
async def test_groq_translation(monkeypatch):
    monkeypatch.setenv("GROQ_MODEL", "openai/gpt-oss-20b")

    def handler(request):
        payload = json.loads(request.content)

        assert payload["stream"] is False
        assert "Python" in payload["messages"][0]["content"]
        assert "Translate" in payload["messages"][0]["content"]

        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {"content": "I use Python."},
                    }
                ]
            },
        )

    service = AsyncLLMService(
        provider="groq",
        api_key="fake-test-key",
        transport=httpx.MockTransport(handler),
    )

    try:
        assert (
            await service.translate_for_retrieval("Je connais Python.")
            == "I use Python."
        )
    finally:
        await service.close()


@pytest.mark.asyncio
async def test_groq_translation_failure():
    service = AsyncLLMService(
        provider="groq",
        api_key="fake-test-key",
        transport=httpx.MockTransport(lambda request: httpx.Response(429)),
    )

    try:
        assert await service.translate_for_retrieval("Bonjour") is None
    finally:
        await service.close()


@pytest.mark.asyncio
async def test_groq_incomplete_stream():
    service = AsyncLLMService(
        provider="groq",
        api_key="fake-test-key",
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                200,
                text=event({"choices": [{"delta": {"content": "Partial"}}]}),
            )
        ),
    )

    try:
        with pytest.raises(RuntimeError, match="Incomplete"):
            async for _ in service.stream("Career", DOCUMENTS):
                pass
    finally:
        await service.close()


@pytest.mark.asyncio
async def test_groq_health_cached():
    calls = []

    def handler(request):
        calls.append(request)
        assert request.method == "GET"
        assert str(request.url).endswith("/models")

        return httpx.Response(
            200,
            json={"data": [{"id": "openai/gpt-oss-20b"}]},
        )

    service = AsyncLLMService(
        provider="groq",
        api_key="fake-test-key",
        transport=httpx.MockTransport(handler),
    )

    try:
        assert await service.check_provider()
        assert await service.check_provider()
        assert len(calls) == 1
    finally:
        await service.close()


def test_groq_requires_key():
    with pytest.raises(ValueError, match="API key"):
        AsyncLLMService(provider="groq", api_key="")


def test_invalid_provider():
    with pytest.raises(ValueError, match="Unsupported"):
        AsyncLLMService(provider="invalid")
