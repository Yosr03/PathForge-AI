import asyncio

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.services.qdrant_async_search import (
    search_chunk_vectors,
    search_occupation_vectors,
    retrieve_chunk_vectors,
)

from app.services.rag_engine import (
    COLLECTION,
    CANDIDATES,
    DENSE_CHUNKS,
)

from app.core.retrieval_filters import (
    build_qdrant_filter,
)


@pytest.fixture
def client():

    client = AsyncMock()

    client.search.return_value = [
        SimpleNamespace(id="a", score=0.85),
        SimpleNamespace(id="b", score=0.72),
    ]

    client.retrieve.return_value = [
        SimpleNamespace(
            id="a",
            vector=[1.0, 0.0],
        )
    ]

    return client


@pytest.mark.asyncio
async def test_chunk_search_parameters(client):

    vector = [1.0, 0.0]

    await search_chunk_vectors(
        client,
        vector,
    )

    client.search.assert_awaited_once_with(
        collection_name=COLLECTION,
        query_vector=vector,
        query_filter=build_qdrant_filter(None),
        limit=CANDIDATES,
        with_payload=False,
    )


@pytest.mark.asyncio
async def test_chunk_search_result_format(client):

    result = await search_chunk_vectors(
        client,
        [1.0, 0.0],
    )

    assert result == [
        {
            "point_id": "a",
            "cosine_score": 0.85,
        },
        {
            "point_id": "b",
            "cosine_score": 0.72,
        },
    ]


@pytest.mark.asyncio
async def test_chunk_search_filters(client):

    filters = {
        "title": "data analyst",
        "chunk_index": 0,
    }

    await search_chunk_vectors(
        client,
        [1.0, 0.0],
        filters,
    )

    assert (
        client.search.await_args.kwargs[
            "query_filter"
        ]
        == build_qdrant_filter(filters)
    )


@pytest.mark.asyncio
async def test_invalid_filters_no_network(client):

    with pytest.raises(ValueError):

        await search_chunk_vectors(
            client,
            [1.0, 0.0],
            {"unknown_filter": "invalid"},
        )

    client.search.assert_not_awaited()


@pytest.mark.asyncio
async def test_empty_search_results(client):

    client.search.return_value = []

    result = await search_chunk_vectors(
        client,
        [1.0, 0.0],
    )

    assert result == []


@pytest.mark.asyncio
async def test_occupation_search_parameters(client):

    vector = [1.0, 0.0]

    await search_occupation_vectors(
        client,
        vector,
    )

    client.search.assert_awaited_once_with(
        collection_name=COLLECTION,
        query_vector=vector,
        query_filter=build_qdrant_filter(None),
        limit=DENSE_CHUNKS,
        with_payload=True,
    )


@pytest.mark.asyncio
async def test_occupation_raw_hits_preserved(client):

    result = await search_occupation_vectors(
        client,
        [1.0, 0.0],
    )

    assert result is client.search.return_value


@pytest.mark.asyncio
async def test_vector_retrieval_parameters(client):

    result = await retrieve_chunk_vectors(
        client,
        ["a"],
    )

    client.retrieve.assert_awaited_once_with(
        collection_name=COLLECTION,
        ids=["a"],
        with_payload=False,
        with_vectors=True,
    )

    assert result[0].vector == [1.0, 0.0]


@pytest.mark.asyncio
async def test_duplicate_ids_removed(client):

    await retrieve_chunk_vectors(
        client,
        ["a", "b", "a"],
    )

    assert (
        client.retrieve.await_args.kwargs["ids"]
        == ["a", "b"]
    )


@pytest.mark.asyncio
async def test_empty_ids_no_network(client):

    result = await retrieve_chunk_vectors(
        client,
        [],
    )

    assert result == []

    client.retrieve.assert_not_awaited()


@pytest.mark.asyncio
async def test_network_error_propagated(client):

    client.search.side_effect = RuntimeError(
        "Qdrant unavailable"
    )

    with pytest.raises(
        RuntimeError,
        match="Qdrant unavailable",
    ):

        await search_chunk_vectors(
            client,
            [1.0, 0.0],
        )


@pytest.mark.asyncio
async def test_search_nonblocking(client):

    started = asyncio.Event()
    release = asyncio.Event()

    async def controlled_search(**kwargs):

        started.set()

        await release.wait()

        return [
            SimpleNamespace(
                id="a",
                score=0.85,
            )
        ]

    client.search.side_effect = controlled_search

    task = asyncio.create_task(
        search_chunk_vectors(
            client,
            [1.0, 0.0],
        )
    )

    try:

        await asyncio.wait_for(
            started.wait(),
            timeout=2,
        )

        await asyncio.sleep(0.01)

        assert not task.done()

    finally:

        release.set()

        result = await task

    assert result[0]["point_id"] == "a"

    client.close.assert_not_awaited()
