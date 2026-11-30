import asyncio
import threading
import json

from contextlib import aclosing
from unittest.mock import MagicMock, AsyncMock, patch

import httpx
import pytest

from app.services.rag_async_service import AsyncRAGService
from app.services.llm_async_service import AsyncLLMService


@pytest.mark.asyncio
async def test_cancelled_rag_initialization(mock_native_qdrant):

    engine = MagicMock()
    engine.client = mock_native_qdrant

    started = threading.Event()
    release = threading.Event()

    def slow_initialization(**kwargs):
        started.set()
        release.wait(timeout=5)
        return engine

    with patch(
        "app.services.rag_async_service.RAGEngine",
        side_effect=slow_initialization,
    ) as factory:

        service = AsyncRAGService()

        task = asyncio.create_task(
            service.initialize()
        )

        try:
            assert await asyncio.to_thread(
                started.wait, 2
            )

            task.cancel()

            with pytest.raises(asyncio.CancelledError):
                await task

            assert not service._initialize_task.cancelled()

        finally:
            release.set()
            await service.close()

        factory.assert_called_once()
        engine.client.close.assert_awaited_once()

        assert service.ready is False
        assert service._engine is None
        assert service._close_task.done()


@pytest.mark.asyncio
async def test_cancelled_rag_close(mock_native_qdrant):

    engine = MagicMock()
    engine.client = mock_native_qdrant

    started = threading.Event()
    release = threading.Event()

    async def slow_close():
        started.set()
        await asyncio.to_thread(release.wait, 5)

    engine.client.close.side_effect = slow_close

    with patch(
        "app.services.rag_async_service.RAGEngine",
        return_value=engine,
    ):

        service = AsyncRAGService()

        await service.initialize()

        task = asyncio.create_task(
            service.close()
        )

        try:
            assert await asyncio.to_thread(
                started.wait, 2
            )

            task.cancel()

            with pytest.raises(asyncio.CancelledError):
                await task

            assert service.ready is False
            assert not service._close_task.cancelled()

        finally:
            release.set()
            await service.close()

        engine.client.close.assert_awaited_once()

        assert service._engine is None
        assert service._close_task.done()


@pytest.mark.asyncio
async def test_concurrent_rag_initialization(mock_native_qdrant):

    engine = MagicMock()
    engine.client = mock_native_qdrant

    with patch(
        "app.services.rag_async_service.RAGEngine",
        return_value=engine,
    ) as factory:

        service = AsyncRAGService()

        try:
            await asyncio.gather(
                service.initialize(),
                service.initialize(),
                service.initialize(),
            )

            assert service.ready is True
            factory.assert_called_once()

        finally:
            await service.close()

        engine.client.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_cancelled_llm_close():

    service = AsyncLLMService()

    started = asyncio.Event()
    release = asyncio.Event()

    original_close = service._client.aclose

    async def slow_close():
        started.set()
        await release.wait()
        await original_close()

    service._client.aclose = AsyncMock(
        side_effect=slow_close
    )

    task = asyncio.create_task(
        service.close()
    )

    try:
        await asyncio.wait_for(
            started.wait(),
            timeout=2,
        )

        task.cancel()

        with pytest.raises(asyncio.CancelledError):
            await task

        assert service.ready is False
        assert not service._close_task.cancelled()

    finally:
        release.set()
        await service.close()

    assert service._client.is_closed is True

    service._client.aclose.assert_awaited_once()


class ControlledStream(httpx.AsyncByteStream):

    def __init__(self):
        self.waiting = asyncio.Event()
        self.release = asyncio.Event()
        self.closed = False

    async def __aiter__(self):

        chunk = {
            "response": "Data analyst",
            "done": False,
        }

        yield (
            json.dumps(chunk) + "\n"
        ).encode("utf-8")

        self.waiting.set()

        await self.release.wait()

    async def aclose(self):
        self.closed = True
        self.release.set()


@pytest.mark.asyncio
async def test_cancelled_llm_stream():

    service = AsyncLLMService()

    controlled_stream = ControlledStream()

    def handler(request):
        return httpx.Response(
            200,
            stream=controlled_stream,
            headers={
                "Content-Type": "application/x-ndjson"
            },
        )

    await service._client.aclose()

    service._client = httpx.AsyncClient(
        transport=httpx.MockTransport(handler)
    )

    documents = [
        {
            "uri": "esco-test-uri",
            "title": "data analyst",
            "text": "Python and SQL skills",
            "rerank_score": 2.42,
        }
    ]

    received = []

    async def consume():

        async with aclosing(
            service.stream(
                "Which career suits my skills?",
                documents,
            )
        ) as stream:

            async for event in stream:
                received.append(event)

    task = asyncio.create_task(consume())

    try:
        await asyncio.wait_for(
            controlled_stream.waiting.wait(),
            timeout=2,
        )

        assert len(received) == 1
        assert received[0]["event"] == "token"

        task.cancel()

        with pytest.raises(asyncio.CancelledError):
            await task

        assert controlled_stream.closed is True

        assert not any(
            event["event"] == "done"
            for event in received
        )

        assert service.ready is True

    finally:
        controlled_stream.release.set()

        if not task.done():
            task.cancel()

            with pytest.raises(asyncio.CancelledError):
                await task

        await service.close()

    assert service._client.is_closed is True


@pytest.fixture(autouse=True)
def mock_chunk_engine():

    with patch(
        "app.services.rag_async_service.ChunkRAGEngine"
    ) as factory:

        yield factory


@pytest.fixture(autouse=True)
def mock_native_qdrant():
    client = MagicMock()
    client.close = AsyncMock()

    with (
        patch(
            "app.services.rag_async_service.create_async_qdrant_client",
            return_value=client,
        ),
        patch(
            "app.services.rag_async_service.load_occupation_points",
            new_callable=AsyncMock,
            return_value=[],
        ),
    ):
        yield client
