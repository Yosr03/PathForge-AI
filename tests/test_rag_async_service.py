import asyncio
import threading
import time

from unittest.mock import MagicMock, AsyncMock, patch

import pytest
import pytest_asyncio

from app.services.rag_async_service import AsyncRAGService


@pytest_asyncio.fixture
async def rag_service(mock_native_qdrant):
    engine = MagicMock()
    engine.client = mock_native_qdrant

    engine.search.return_value = {
        "query": "Python skills",
        "results": [
            {
                "uri": "esco-test-uri",
                "title": "data analyst",
                "rerank_score": 2.42,
                "text": "Python and SQL skills",
            }
        ],
        "timings_ms": {"total": 100.0},
    }

    with patch(
        "app.services.rag_async_service.RAGEngine",
        return_value=engine,
    ) as factory:

        service = AsyncRAGService()

        async def search_occupations(_, query):
            return await asyncio.to_thread(
                engine.search, query
            )

        orchestrator = MagicMock()
        orchestrator.search_occupations = AsyncMock(
            side_effect=search_occupations
        )

        with patch(
            "app.services.rag_async_service.AsyncHybridOrchestrator",
            return_value=orchestrator,
        ):
            try:
                yield service, engine, factory
            finally:
                await service.close()
        return



@pytest.mark.asyncio
async def test_initialization(rag_service):
    service, engine, factory = rag_service

    assert service.ready is False

    await service.initialize()

    assert service.ready is True
    factory.assert_called_once()


@pytest.mark.asyncio
async def test_initialize_only_once(rag_service):
    service, engine, factory = rag_service

    await service.initialize()
    await service.initialize()

    factory.assert_called_once()


@pytest.mark.asyncio
async def test_async_search(rag_service):
    service, engine, factory = rag_service

    await service.initialize()

    result = await service.search("Python skills")

    assert result["results"][0]["title"] == "data analyst"
    assert result["timings_ms"]["total"] == 100.0

    engine.search.assert_called_once_with("Python skills")


@pytest.mark.asyncio
async def test_search_before_initialization(rag_service):
    service, engine, factory = rag_service

    with pytest.raises(RuntimeError):
        await service.search("Python skills")


@pytest.mark.asyncio
@pytest.mark.parametrize("query", ["", "   ", None])
async def test_invalid_query(rag_service, query):
    service, engine, factory = rag_service

    await service.initialize()

    with pytest.raises(ValueError):
        await service.search(query)

    engine.search.assert_not_called()


@pytest.mark.asyncio
async def test_event_loop_not_blocked(rag_service):
    service, engine, factory = rag_service

    await service.initialize()

    started = threading.Event()
    release = threading.Event()

    def slow_search(query):
        started.set()
        release.wait(timeout=5)
        return {"query": query, "results": []}

    engine.search.side_effect = slow_search

    task = asyncio.create_task(
        service.search("Python skills")
    )

    try:
        assert await asyncio.to_thread(started.wait, 2)

        await asyncio.sleep(0.01)

        assert not task.done()
    finally:
        release.set()
        await task


@pytest.mark.asyncio
async def test_concurrent_searches(rag_service):
    service, engine, factory = rag_service

    await service.initialize()

    active = 0
    max_active = 0
    lock = threading.Lock()

    def slow_search(query):
        nonlocal active, max_active

        with lock:
            active += 1
            max_active = max(max_active, active)

        try:
            time.sleep(0.05)
            return {"query": query, "results": []}
        finally:
            with lock:
                active -= 1

    engine.search.side_effect = slow_search

    results = await asyncio.gather(
        service.search("Python skills"),
        service.search("SQL skills"),
        service.search("Machine learning skills"),
    )

    assert len(results) == 3
    assert engine.search.call_count == 3
    assert max_active == 1


@pytest.mark.asyncio
async def test_cancelled_search_no_overlap(rag_service):
    service, engine, factory = rag_service

    await service.initialize()

    started = threading.Event()
    release = threading.Event()
    second_started = threading.Event()

    def controlled_search(query):
        if query == "First query":
            started.set()
            release.wait(timeout=5)
        else:
            second_started.set()

        return {"query": query, "results": []}

    engine.search.side_effect = controlled_search

    first = asyncio.create_task(
        service.search("First query")
    )

    second = None

    try:
        assert await asyncio.to_thread(started.wait, 2)

        first.cancel()

        with pytest.raises(asyncio.CancelledError):
            await first

        second = asyncio.create_task(
            service.search("Second query")
        )

        await asyncio.sleep(0.05)

        assert not second_started.is_set()

    finally:
        release.set()

        if second is not None:
            await second


@pytest.mark.asyncio
async def test_close_service(rag_service):
    service, engine, factory = rag_service

    await service.initialize()
    await service.close()

    assert service.ready is False

    engine.client.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_close_only_once(rag_service):
    service, engine, factory = rag_service

    await service.initialize()

    await service.close()
    await service.close()

    engine.client.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_search_after_close(rag_service):
    service, engine, factory = rag_service

    await service.initialize()
    await service.close()

    with pytest.raises(RuntimeError):
        await service.search("Python skills")


@pytest.mark.asyncio
async def test_initialize_after_close(rag_service):
    service, engine, factory = rag_service

    await service.close()

    with pytest.raises(RuntimeError):
        await service.initialize()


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
