from unittest.mock import MagicMock

import pytest

from app.services.rag_chunk_engine import ChunkRAGEngine


@pytest.fixture
def engine():

    instance = ChunkRAGEngine.__new__(
        ChunkRAGEngine
    )

    instance.chunks = {
        str(i): {
            "point_id": str(i),
            "uri": f"esco-test-{i}",
            "title": f"Occupation {i}",
            "chunk_index": 0,
            "text": f"ESCO document {i}",
            "source": "ESCO",
        }
        for i in range(20)
    }

    instance.embedding_model = MagicMock()

    instance.embedding_model.encode.return_value.tolist.return_value = [
        0.1, 0.2
    ]

    ids = list(instance.chunks)

    instance.dense_search_details = MagicMock(
        return_value=[
            {
                "point_id": pid,
                "cosine_score": 0.8,
            }
            for pid in ids
        ]
    )

    instance.bm25_search = MagicMock(
        return_value=ids
    )

    instance.reranker = MagicMock()

    instance.reranker.predict.return_value = [
        float(i) for i in range(20)
    ]

    return instance


def test_default_top_k(engine):

    result = engine.search("Python skills")

    assert result["top_k"] == 5
    assert len(result["results"]) == 5


@pytest.mark.parametrize(
    "top_k",
    [1, 3, 5, 10, 20],
)
def test_dynamic_top_k(engine, top_k):

    result = engine.search(
        "Python skills",
        top_k=top_k,
    )

    assert result["top_k"] == top_k
    assert len(result["results"]) == top_k

    scores = [
        chunk["rerank_score"]
        for chunk in result["results"]
    ]

    assert scores == sorted(
        scores,
        reverse=True,
    )


@pytest.mark.parametrize(
    "top_k",
    [0, -1, 21, None, "5", 2.5, True],
)
def test_invalid_top_k(engine, top_k):

    with pytest.raises(
        ValueError,
        match="top_k",
    ):
        engine.search(
            "Python skills",
            top_k=top_k,
        )

    engine.dense_search_details.assert_not_called()


def test_chunk_identifiers_preserved(engine):

    result = engine.search(
        "Python skills",
        top_k=5,
    )

    for chunk in result["results"]:

        original = engine.chunks[
            chunk["point_id"]
        ]

        assert chunk["uri"] == original["uri"]
        assert chunk["text"] == original["text"]
        assert chunk["source"] == original["source"]
        assert "rrf_score" in chunk
        assert "rerank_score" in chunk


def test_fewer_candidates_than_requested(engine):

    engine.dense_search_details.return_value = [
        {"point_id": "0", "cosine_score": 0.8},
        {"point_id": "1", "cosine_score": 0.7},
    ]
    engine.bm25_search.return_value = ["0", "1"]

    engine.reranker.predict.return_value = [
        0.5, 0.8
    ]

    result = engine.search(
        "Python skills",
        top_k=10,
    )

    assert len(result["results"]) == 2
