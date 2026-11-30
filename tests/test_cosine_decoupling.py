from types import SimpleNamespace

import pytest

from app.services.rag_chunk_engine import ChunkRAGEngine


@pytest.fixture
def engine():

    engine = ChunkRAGEngine.__new__(
        ChunkRAGEngine
    )

    engine.client = None

    return engine


def test_missing_ids(engine):

    chunks = [
        {"point_id": "a", "cosine_score": 0.8},
        {"point_id": "b", "cosine_score": None},
        {"point_id": "c", "cosine_score": None},
    ]

    assert engine.missing_cosine_ids(
        chunks
    ) == ["b", "c"]


def test_missing_ids_unique(engine):

    chunks = [
        {"point_id": "a", "cosine_score": None},
        {"point_id": "a", "cosine_score": None},
        {"point_id": "b", "cosine_score": 0.0},
    ]

    assert engine.missing_cosine_ids(
        chunks
    ) == ["a"]


def test_apply_without_network(engine):

    chunks = [
        {"point_id": "a", "cosine_score": None}
    ]

    points = [
        SimpleNamespace(
            id="a",
            vector=[1.0, 0.0],
        )
    ]

    result = engine.apply_cosine_scores(
        chunks,
        [1.0, 0.0],
        points,
    )

    assert result[0]["cosine_score"] == (
        pytest.approx(1.0)
    )

    assert engine.client is None


def test_original_score_preserved(engine):

    chunks = [
        {"point_id": "a", "cosine_score": 0.82},
        {"point_id": "b", "cosine_score": None},
    ]

    points = [
        SimpleNamespace(
            id="b",
            vector=[0.0, 1.0],
        )
    ]

    result = engine.apply_cosine_scores(
        chunks,
        [1.0, 0.0],
        points,
    )

    assert result[0]["cosine_score"] == 0.82

    assert result[1]["cosine_score"] == (
        pytest.approx(0.0)
    )


def test_input_not_modified(engine):

    chunks = [
        {"point_id": "a", "cosine_score": None}
    ]

    points = [
        SimpleNamespace(
            id="a",
            vector=[1.0, 0.0],
        )
    ]

    result = engine.apply_cosine_scores(
        chunks,
        [1.0, 0.0],
        points,
    )

    assert chunks[0]["cosine_score"] is None
    assert result[0]["cosine_score"] == 1.0


def test_missing_vector_rejected(engine):

    chunks = [
        {"point_id": "a", "cosine_score": None}
    ]

    with pytest.raises(
        RuntimeError,
        match="Missing Qdrant vector",
    ):

        engine.apply_cosine_scores(
            chunks,
            [1.0, 0.0],
            [],
        )


def test_no_missing_scores(engine):

    chunks = [
        {"point_id": "a", "cosine_score": 0.0}
    ]

    result = engine.apply_cosine_scores(
        chunks,
        [1.0, 0.0],
        [],
    )

    assert result == chunks


def test_ranking_and_metadata_preserved(engine):

    chunks = [
        {
            "point_id": "b",
            "cosine_score": None,
            "rerank_score": 3.0,
            "rrf_score": 0.02,
        },
        {
            "point_id": "a",
            "cosine_score": 0.8,
            "rerank_score": 2.0,
            "rrf_score": 0.03,
        },
    ]

    points = [
        SimpleNamespace(
            id="b",
            vector=[1.0, 0.0],
        )
    ]

    result = engine.apply_cosine_scores(
        chunks,
        [1.0, 0.0],
        points,
    )

    assert [
        row["point_id"] for row in result
    ] == ["b", "a"]

    assert [
        row["rerank_score"] for row in result
    ] == [3.0, 2.0]

    assert [
        row["rrf_score"] for row in result
    ] == [0.02, 0.03]
