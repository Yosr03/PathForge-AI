import asyncio
import threading

from unittest.mock import MagicMock, AsyncMock, patch

import pytest
import pytest_asyncio

from app.schemas.chat import ChunkCitation
from app.services.rag_async_service import AsyncRAGService


@pytest_asyncio.fixture
async def setup_service(mock_native_qdrant):

    base_engine = MagicMock()
    base_engine.client = mock_native_qdrant
    chunk_engine = MagicMock()

    chunk_engine.client = base_engine.client
    chunk_engine.embedding_model = base_engine.embedding_model
    chunk_engine.reranker = base_engine.reranker

    chunk_engine.search.return_value = {
        "query": "Python skills",
        "mode": "chunk",
        "top_k": 5,
        "filters": {},
        "total_ms": 100.0,
        "results": [
            {
                "point_id": "cad0425a-f24c-5fef-be66-c506e448f799",
                "uri": "esco-test-uri",
                "title": "data analyst",
                "text": "Python and SQL skills",
                "source": "ESCO v1.2.1",
                "type": "occupation",
                "chunk_index": 0,
                "cosine_score": 0.82,
                "rrf_score": 0.031,
                "rerank_score": -3.65,
            }
        ],
    }

    with (
        patch(
            "app.services.rag_async_service.RAGEngine",
            return_value=base_engine,
        ) as base_factory,
        patch(
            "app.services.rag_async_service.ChunkRAGEngine",
            return_value=chunk_engine,
        ) as chunk_factory,
    ):

        service = AsyncRAGService()

        async def search_occupations(_, query):
            return await asyncio.to_thread(
                base_engine.search, query
            )

        async def search_chunks(_, query, **kwargs):
            return await asyncio.to_thread(
                chunk_engine.search, query, **kwargs
            )

        orchestrator = MagicMock()
        orchestrator.search_occupations = AsyncMock(
            side_effect=search_occupations
        )
        orchestrator.search_chunks = AsyncMock(
            side_effect=search_chunks
        )

        with patch(
            "app.services.rag_async_service.AsyncHybridOrchestrator",
            return_value=orchestrator,
        ):
            try:
                yield (
                    service,
                    base_engine,
                    chunk_engine,
                    base_factory,
                    chunk_factory,
                )
            finally:
                await service.close()
        return


@pytest.mark.asyncio
async def test_shared_engine_initialization(setup_service):

    service, base, chunk, bf, cf = setup_service

    await service.initialize()

    assert service.ready is True

    bf.assert_called_once()
    cf.assert_called_once_with(engine=base, points=[])

    assert service._engine is base
    assert service._chunk_engine is chunk


@pytest.mark.asyncio
async def test_initialize_both_only_once(setup_service):

    service, base, chunk, bf, cf = setup_service

    await asyncio.gather(
        service.initialize(),
        service.initialize(),
        service.initialize(),
    )

    bf.assert_called_once()
    cf.assert_called_once_with(engine=base, points=[])


@pytest.mark.asyncio
async def test_async_chunk_search(setup_service):

    service, base, chunk, bf, cf = setup_service

    await service.initialize()

    result = await service.search_chunks(
        "Python skills"
    )

    assert len(result["results"]) == 1
    assert len(result["citations"]) == 1

    citation = result["citations"][0]

    assert isinstance(citation, ChunkCitation)

    assert (
        citation.chunk_id
        == result["results"][0]["point_id"]
    )

    assert citation.score == 0.031
    assert citation.metadata["rerank_score"] == -3.65
    assert citation.metadata["cosine_score"] == 0.82

    chunk.search.assert_called_once_with(
        "Python skills",
        top_k=5,
        filters={},
    )

    base.search.assert_not_called()


@pytest.mark.asyncio
async def test_top_k_and_filters_forwarded(setup_service):

    service, base, chunk, bf, cf = setup_service

    await service.initialize()

    await service.search_chunks(
        "Python skills",
        top_k=10,
        filters={"title": " data analyst "},
    )

    chunk.search.assert_called_once_with(
        "Python skills",
        top_k=10,
        filters={"title": "data analyst"},
    )


@pytest.mark.asyncio
async def test_empty_chunk_results(setup_service):

    service, base, chunk, bf, cf = setup_service

    await service.initialize()

    chunk.search.return_value = {
        "results": [],
        "total_ms": 100.0,
    }

    result = await service.search_chunks(
        "Python skills"
    )

    assert result["results"] == []
    assert result["citations"] == []


@pytest.mark.asyncio
async def test_search_before_initialization(setup_service):

    service, base, chunk, bf, cf = setup_service

    with pytest.raises(RuntimeError):

        await service.search_chunks(
            "Python skills"
        )

    chunk.search.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "query",
    ["", "   ", None],
)
async def test_invalid_query(setup_service, query):

    service, base, chunk, bf, cf = setup_service

    await service.initialize()

    with pytest.raises(ValueError):
        await service.search_chunks(query)

    chunk.search.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "top_k",
    [0, -1, 21, True, "5"],
)
async def test_invalid_top_k(setup_service, top_k):

    service, base, chunk, bf, cf = setup_service

    await service.initialize()

    with pytest.raises(ValueError):

        await service.search_chunks(
            "Python skills",
            top_k=top_k,
        )

    chunk.search.assert_not_called()


@pytest.mark.asyncio
async def test_invalid_filters(setup_service):

    service, base, chunk, bf, cf = setup_service

    await service.initialize()

    with pytest.raises(ValueError):

        await service.search_chunks(
            "Python skills",
            filters={"country": "France"},
        )

    chunk.search.assert_not_called()


@pytest.mark.asyncio
async def test_historical_search_preserved(setup_service):

    service, base, chunk, bf, cf = setup_service

    await service.initialize()

    await service.search("Python skills")

    base.search.assert_called_once_with(
        "Python skills"
    )

    chunk.search.assert_not_called()


@pytest.mark.asyncio
async def test_shared_client_closed_once(setup_service):

    service, base, chunk, bf, cf = setup_service

    await service.initialize()

    await service.close()
    await service.close()

    base.client.close.assert_awaited_once()

    assert service._engine is None
    assert service._chunk_engine is None
    assert service.ready is False


@pytest.mark.asyncio
async def test_chunk_search_after_close(setup_service):

    service, base, chunk, bf, cf = setup_service

    await service.initialize()
    await service.close()

    with pytest.raises(RuntimeError):

        await service.search_chunks(
            "Python skills"
        )


@pytest.mark.asyncio
async def test_chunk_initialization_failure(setup_service):

    service, base, chunk, bf, cf = setup_service

    cf.side_effect = RuntimeError(
        "Chunk initialization failed"
    )

    with pytest.raises(
        RuntimeError,
        match="Chunk initialization failed",
    ):

        await service.initialize()

    assert service.ready is False

    await service.close()

    base.client.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_chunk_search_nonblocking(setup_service):

    service, base, chunk, bf, cf = setup_service

    await service.initialize()

    started = threading.Event()
    release = threading.Event()

    def slow_search(*args, **kwargs):

        started.set()
        release.wait(timeout=5)

        return {"results": []}

    chunk.search.side_effect = slow_search

    task = asyncio.create_task(
        service.search_chunks("Python skills")
    )

    try:

        assert await asyncio.to_thread(
            started.wait, 2
        )

        await asyncio.sleep(0.01)

        assert not task.done()

    finally:

        release.set()
        await task


@pytest.mark.asyncio
async def test_cancelled_chunk_search_no_overlap(setup_service):

    service, base, chunk, bf, cf = setup_service

    await service.initialize()

    started = threading.Event()
    release = threading.Event()
    historical_started = threading.Event()

    def slow_chunk_search(*args, **kwargs):

        started.set()
        release.wait(timeout=5)

        return {"results": []}

    def historical_search(query):

        historical_started.set()

        return {"results": []}

    chunk.search.side_effect = slow_chunk_search
    base.search.side_effect = historical_search

    first = asyncio.create_task(
        service.search_chunks("Python skills")
    )

    second = None

    try:

        assert await asyncio.to_thread(
            started.wait, 2
        )

        first.cancel()

        with pytest.raises(asyncio.CancelledError):
            await first

        second = asyncio.create_task(
            service.search("SQL skills")
        )

        await asyncio.sleep(0.05)

        assert not historical_started.is_set()

    finally:

        release.set()

        if second is not None:
            await second


@pytest.mark.asyncio
async def test_close_waits_for_cancelled_chunk_search(setup_service):

    service, base, chunk, bf, cf = setup_service

    await service.initialize()

    started = threading.Event()
    release = threading.Event()

    def slow_search(*args, **kwargs):

        started.set()
        release.wait(timeout=5)

        return {"results": []}

    chunk.search.side_effect = slow_search

    task = asyncio.create_task(
        service.search_chunks("Python skills")
    )

    closing = None

    try:

        assert await asyncio.to_thread(
            started.wait, 2
        )

        task.cancel()

        with pytest.raises(asyncio.CancelledError):
            await task

        closing = asyncio.create_task(
            service.close()
        )

        await asyncio.sleep(0.05)

        base.client.close.assert_not_called()

    finally:

        release.set()

        if closing is not None:
            await closing

    base.client.close.assert_awaited_once()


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
