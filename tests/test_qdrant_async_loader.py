import asyncio

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from app.services.qdrant_async_loader import (
    create_async_qdrant_client,
    load_occupation_points,
    QDRANT_URL,
    QDRANT_TIMEOUT,
    PAGE_SIZE,
)

from app.services.rag_engine import COLLECTION
from app.core.retrieval_filters import build_qdrant_filter


def make_point(pid):

    return SimpleNamespace(
        id=pid,
        payload={
            "type": "occupation",
            "title": "data analyst",
            "text": "Python SQL data analysis",
        },
    )


@pytest.fixture
def client():

    client = AsyncMock()

    client.get_collection.return_value = (
        SimpleNamespace(points_count=2)
    )

    client.scroll.return_value = (
        [make_point("a"), make_point("b")],
        None,
    )

    return client


def test_async_client_factory():

    with patch(
        "app.services.qdrant_async_loader.AsyncQdrantClient"
    ) as factory:

        result = create_async_qdrant_client()

        factory.assert_called_once_with(
            url=QDRANT_URL,
            timeout=QDRANT_TIMEOUT,
        )

        assert result is factory.return_value


@pytest.mark.asyncio
async def test_collection_inspection(client):

    await load_occupation_points(client)

    client.get_collection.assert_awaited_once_with(
        COLLECTION
    )


@pytest.mark.asyncio
async def test_single_page(client):

    points = await load_occupation_points(client)

    assert [point.id for point in points] == [
        "a", "b"
    ]

    client.scroll.assert_awaited_once_with(
        collection_name=COLLECTION,
        scroll_filter=build_qdrant_filter(None),
        limit=PAGE_SIZE,
        offset=None,
        with_payload=True,
        with_vectors=False,
    )


@pytest.mark.asyncio
async def test_multiple_pages(client):

    client.scroll.side_effect = [
        ([make_point("a")], "offset-1"),
        ([make_point("b")], None),
    ]

    points = await load_occupation_points(client)

    assert [point.id for point in points] == [
        "a", "b"
    ]

    assert client.scroll.await_count == 2

    calls = client.scroll.await_args_list

    assert calls[0].kwargs["offset"] is None

    assert (
        calls[1].kwargs["offset"]
        == "offset-1"
    )


@pytest.mark.asyncio
async def test_empty_collection(client):

    client.get_collection.return_value = (
        SimpleNamespace(points_count=0)
    )

    with pytest.raises(
        ValueError,
        match="collection is empty",
    ):

        await load_occupation_points(client)

    client.scroll.assert_not_awaited()


@pytest.mark.asyncio
async def test_no_occupation_points(client):

    client.scroll.return_value = ([], None)

    with pytest.raises(
        ValueError,
        match="No occupation points",
    ):

        await load_occupation_points(client)


@pytest.mark.asyncio
async def test_duplicate_points_rejected(client):

    client.scroll.side_effect = [
        ([make_point("a")], "offset-1"),
        ([make_point("a")], None),
    ]

    with pytest.raises(
        RuntimeError,
        match="Duplicate Qdrant point",
    ):

        await load_occupation_points(client)


@pytest.mark.asyncio
async def test_repeated_offset_rejected(client):

    client.scroll.side_effect = [
        ([make_point("a")], "offset-1"),
        ([make_point("b")], "offset-1"),
    ]

    with pytest.raises(
        RuntimeError,
        match="Repeated Qdrant pagination",
    ):

        await load_occupation_points(client)


@pytest.mark.asyncio
async def test_network_error_propagated(client):

    client.scroll.side_effect = RuntimeError(
        "Qdrant unavailable"
    )

    with pytest.raises(
        RuntimeError,
        match="Qdrant unavailable",
    ):

        await load_occupation_points(client)

    client.close.assert_not_awaited()


@pytest.mark.asyncio
async def test_async_scroll_nonblocking(client):

    started = asyncio.Event()
    release = asyncio.Event()

    async def controlled_scroll(**kwargs):

        started.set()

        await release.wait()

        return [make_point("a")], None

    client.scroll.side_effect = controlled_scroll

    task = asyncio.create_task(
        load_occupation_points(client)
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

        points = await task

    assert len(points) == 1

    client.close.assert_not_awaited()
