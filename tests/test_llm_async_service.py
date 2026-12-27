import json

import httpx
import pytest
import pytest_asyncio

from app.services.llm_async_service import AsyncLLMService

QUERY = "Which career suits my Python and SQL skills?"

DOCUMENTS = [
    {
        "uri": "http://data.europa.eu/esco/occupation/test",
        "title": "data analyst",
        "text": "Analyse data using Python and SQL.",
        "rerank_score": 2.42,
    }
]


@pytest_asyncio.fixture
async def service():
    instance = AsyncLLMService(transport=httpx.MockTransport(_unexpected_request))

    try:
        yield instance
    finally:
        await instance.close()


async def configure_transport(service, handler):
    await service._client.aclose()

    service._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))


async def collect_events(service):
    return [
        event
        async for event in service.stream(
            QUERY,
            DOCUMENTS,
        )
    ]


def make_response(chunks):
    content = "\n".join(json.dumps(chunk) for chunk in chunks)

    return httpx.Response(
        200,
        content=content + "\n",
        headers={"Content-Type": "application/x-ndjson"},
    )


@pytest.mark.asyncio
async def test_service_ready(service):
    assert service.ready is True


@pytest.mark.asyncio
async def test_build_payload(service):
    payload = service.build_payload(
        QUERY,
        DOCUMENTS,
        stream=True,
    )

    prompt = payload["prompt"]

    assert payload["model"] == "gemma2:2b"
    assert payload["stream"] is True

    assert QUERY in prompt
    assert DOCUMENTS[0]["text"] in prompt
    assert "data analyst" in prompt

    assert "[SOURCE 1]" in prompt
    assert "matching source number" in prompt
    assert "Never invent or infer student skills" in prompt
    assert "Do not list declared skills as missing" in prompt
    assert "R\u00e9ponds exclusivement en fran\u00e7ais" in prompt
    assert "USER INPUT:" in prompt
    assert "ESCO SOURCES:" in prompt
    assert "Answer in English" not in prompt

    assert payload["options"]["temperature"] == 0
    assert payload["options"]["num_predict"] == 180
    assert payload["options"]["num_ctx"] == 4096


@pytest.mark.asyncio
@pytest.mark.parametrize("query", ["", "   ", None])
async def test_invalid_query(service, query):
    with pytest.raises(ValueError):
        service.build_payload(
            query,
            DOCUMENTS,
            stream=True,
        )


@pytest.mark.asyncio
async def test_empty_documents(service):
    with pytest.raises(ValueError):
        service.build_payload(
            QUERY,
            [],
            stream=True,
        )


@pytest.mark.asyncio
async def test_successful_stream(service):

    def handler(request):
        payload = json.loads(request.content)

        assert request.method == "POST"
        assert request.url.path == "/api/generate"
        assert payload["stream"] is True

        return make_response(
            [
                {
                    "response": "Data",
                    "done": False,
                },
                {
                    "response": " analyst",
                    "done": False,
                },
                {
                    "response": "",
                    "done": True,
                    "model": "gemma2:2b",
                    "prompt_eval_count": 120,
                    "load_duration": 2_000_000,
                    "prompt_eval_duration": 15_000_000,
                    "eval_duration": 4_000_000,
                    "total_duration": 21_000_000,
                    "eval_count": 2,
                    "done_reason": "stop",
                },
            ]
        )

    await configure_transport(service, handler)

    events = await collect_events(service)

    assert len(events) == 3

    assert events[0]["event"] == "token"
    assert events[1]["event"] == "token"
    assert events[2]["event"] == "done"

    answer = "".join(
        event["data"]["text"] for event in events if event["event"] == "token"
    )

    assert answer == "Data analyst"

    metrics = events[-1]["data"]

    assert metrics["model"] == "gemma2:2b"
    assert metrics["prompt_eval_count"] == 120
    assert metrics["prompt_bytes"] > 0
    assert metrics["ollama_timings_ms"] == {
        "load": 2.0,
        "prompt_eval": 15.0,
        "eval": 4.0,
        "total": 21.0,
    }
    assert metrics["eval_count"] == 2
    assert metrics["done_reason"] == "stop"

    assert metrics["ttft_ms"] >= 0
    assert metrics["generation_ms"] >= metrics["ttft_ms"]


@pytest.mark.asyncio
async def test_empty_fragments_are_ignored(service):

    def handler(request):
        return make_response(
            [
                {"response": "", "done": False},
                {"response": "Data analyst", "done": False},
                {"response": "", "done": True},
            ]
        )

    await configure_transport(service, handler)

    events = await collect_events(service)

    assert len(events) == 2
    assert events[0]["event"] == "token"
    assert events[1]["event"] == "done"


@pytest.mark.asyncio
async def test_http_error(service):

    def handler(request):
        return httpx.Response(
            500,
            json={"error": "Internal server error"},
        )

    await configure_transport(service, handler)

    with pytest.raises(httpx.HTTPStatusError):
        await collect_events(service)


@pytest.mark.asyncio
async def test_ollama_error(service):

    def handler(request):
        return make_response([{"error": "Model execution failed."}])

    await configure_transport(service, handler)

    with pytest.raises(
        RuntimeError,
        match="Model execution failed",
    ):
        await collect_events(service)


@pytest.mark.asyncio
async def test_invalid_json(service):

    def handler(request):
        return httpx.Response(
            200,
            content="invalid json\n",
        )

    await configure_transport(service, handler)

    with pytest.raises(json.JSONDecodeError):
        await collect_events(service)


@pytest.mark.asyncio
async def test_incomplete_stream(service):

    def handler(request):
        return make_response(
            [
                {
                    "response": "Partial answer",
                    "done": False,
                }
            ]
        )

    await configure_transport(service, handler)

    with pytest.raises(
        RuntimeError,
        match="ended before completion",
    ):
        await collect_events(service)


@pytest.mark.asyncio
async def test_connection_error(service):

    def handler(request):
        raise httpx.ConnectError(
            "Ollama unavailable",
            request=request,
        )

    await configure_transport(service, handler)

    with pytest.raises(httpx.ConnectError):
        await collect_events(service)


@pytest.mark.asyncio
async def test_timeout(service):

    def handler(request):
        raise httpx.ReadTimeout(
            "Ollama timeout",
            request=request,
        )

    await configure_transport(service, handler)

    with pytest.raises(httpx.ReadTimeout):
        await collect_events(service)


@pytest.mark.asyncio
async def test_close_service(service):
    await service.close()

    assert service.ready is False
    assert service._client.is_closed is True


@pytest.mark.asyncio
async def test_close_twice(service):
    await service.close()
    await service.close()

    assert service.ready is False


@pytest.mark.asyncio
async def test_stream_after_close(service):
    await service.close()

    with pytest.raises(
        RuntimeError,
        match="LLM service is closed",
    ):
        await collect_events(service)


def _unexpected_request(request):
    raise AssertionError(f"Unexpected external HTTP request: {request.url}")
