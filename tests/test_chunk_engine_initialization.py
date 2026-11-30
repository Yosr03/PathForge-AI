from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.services.rag_chunk_engine import ChunkRAGEngine
from app.services.rag_engine import COLLECTION


def make_point(pid, document_type="occupation"):

    return SimpleNamespace(
        id=pid,
        payload={
            "occupation_uri": f"esco-{pid}",
            "title": "data analyst",
            "chunk_index": 0,
            "text": "Python SQL data analysis",
            "source": "ESCO v1.2.1",
            "type": document_type,
        },
    )


@pytest.fixture
def base_engine():

    engine = MagicMock()

    engine.client.scroll.return_value = (
        [make_point("a")],
        None,
    )

    return engine


def test_historical_constructor(base_engine):

    engine = ChunkRAGEngine(
        engine=base_engine
    )

    base_engine.client.scroll.assert_called_once_with(
        collection_name=COLLECTION,
        limit=256,
        offset=None,
        with_payload=True,
        with_vectors=False,
    )

    assert engine.ids == ["a"]
    assert len(engine.chunks) == 1


def test_preloaded_points_no_network(base_engine):

    engine = ChunkRAGEngine(
        engine=base_engine,
        points=[
            make_point("b"),
            make_point("a"),
        ],
    )

    base_engine.client.scroll.assert_not_called()

    assert engine.ids == ["a", "b"]
    assert len(engine.chunks) == 2


def test_preloaded_points_without_client(base_engine):

    base_engine.client = None

    engine = ChunkRAGEngine(
        engine=base_engine,
        points=[make_point("a")],
    )

    assert engine.client is None
    assert engine.ids == ["a"]
    assert engine.bm25 is not None


def test_shared_models_preserved(base_engine):

    engine = ChunkRAGEngine(
        engine=base_engine,
        points=[make_point("a")],
    )

    assert engine.embedding_model is (
        base_engine.embedding_model
    )

    assert engine.reranker is (
        base_engine.reranker
    )


def test_historical_scroll_pagination(base_engine):

    base_engine.client.scroll.side_effect = [
        ([make_point("a")], "next-offset"),
        ([make_point("b")], None),
    ]

    engine = ChunkRAGEngine(
        engine=base_engine
    )

    assert engine.ids == ["a", "b"]

    calls = base_engine.client.scroll.call_args_list

    assert len(calls) == 2
    assert calls[0].kwargs["offset"] is None
    assert calls[1].kwargs["offset"] == "next-offset"


def test_non_occupation_points_ignored(base_engine):

    engine = ChunkRAGEngine(
        engine=base_engine,
        points=[
            make_point("a"),
            make_point("b", "skill"),
        ],
    )

    assert engine.ids == ["a"]

    assert engine.chunks["a"] == {
        "point_id": "a",
        "uri": "esco-a",
        "title": "data analyst",
        "chunk_index": 0,
        "text": "Python SQL data analysis",
        "source": "ESCO v1.2.1",
        "type": "occupation",
    }


def test_empty_preloaded_points_rejected(base_engine):

    with pytest.raises(
        ValueError,
        match="No occupation chunks",
    ):

        ChunkRAGEngine(
            engine=base_engine,
            points=[],
        )

    base_engine.client.scroll.assert_not_called()


def test_missing_client_and_points_rejected(base_engine):

    base_engine.client = None

    with pytest.raises(
        RuntimeError,
        match="Qdrant client or preloaded points",
    ):

        ChunkRAGEngine(
            engine=base_engine
        )
