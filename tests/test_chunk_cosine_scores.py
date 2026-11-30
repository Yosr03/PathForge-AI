from unittest.mock import MagicMock
from types import SimpleNamespace

import pytest

from app.services.rag_chunk_engine import ChunkRAGEngine


@pytest.fixture
def engine():

    instance = ChunkRAGEngine.__new__(
        ChunkRAGEngine
    )

    instance.chunks = {
        pid: {
            "point_id": pid,
            "uri": f"esco-{pid}",
            "title": f"Occupation {pid}",
            "text": f"Document {pid}",
            "chunk_index": 0,
            "source": "ESCO v1.2.1",
            "type": "occupation",
        }
        for pid in ["a", "b", "c"]
    }

    instance.embedding_model = MagicMock()

    instance.embedding_model.encode.return_value.tolist.return_value = [
        0.1, 0.2
    ]

    instance.client = MagicMock()

    stored_vectors = {
        "a": [0.1, 0.2],
        "b": [0.2, 0.1],
        "c": [0.2, 0.4],
    }

    def retrieve_vectors(**kwargs):

        return [
            SimpleNamespace(
                id=pid,
                vector=stored_vectors[pid],
            )
            for pid in kwargs["ids"]
        ]

    instance.client.retrieve.side_effect = retrieve_vectors

    hit_a = MagicMock()
    hit_a.id = "a"
    hit_a.score = 0.85

    hit_b = MagicMock()
    hit_b.id = "b"
    hit_b.score = 0.65

    instance.client.search.return_value = [
        hit_a, hit_b
    ]

    instance.bm25_search = MagicMock(
        return_value=["a", "c"]
    )

    instance.reranker = MagicMock()

    instance.reranker.predict.return_value = [
        2.0, 1.0, 3.0
    ]

    return instance


def test_dense_search_details(engine):

    result = engine.dense_search_details(
        "Python skills"
    )

    assert result == [
        {"point_id": "a", "cosine_score": 0.85},
        {"point_id": "b", "cosine_score": 0.65},
    ]


def test_dense_search_compatibility(engine):

    assert engine.dense_search(
        "Python skills"
    ) == ["a", "b"]


def test_cosine_scores_after_reranking(engine):

    result = engine.search(
        "Python skills"
    )

    by_id = {
        chunk["point_id"]: chunk
        for chunk in result["results"]
    }

    assert by_id["a"]["cosine_score"] == 0.85
    assert by_id["b"]["cosine_score"] == 0.65
    assert by_id["c"]["cosine_score"] == pytest.approx(1.0)


def test_cosine_scores_before_reranking(engine):

    result = engine.search(
        "Python skills"
    )

    by_id = {
        chunk["point_id"]: chunk
        for chunk in result["before_reranking"]
    }

    assert by_id["a"]["cosine_score"] == 0.85
    assert by_id["b"]["cosine_score"] == 0.65
    assert by_id["c"]["cosine_score"] is None


def test_scores_do_not_modify_cached_chunks(engine):

    engine.search("Python skills")

    for chunk in engine.chunks.values():

        assert "cosine_score" not in chunk
        assert "rrf_score" not in chunk
        assert "rerank_score" not in chunk


def test_dense_results_exposed(engine):

    result = engine.search(
        "Python skills"
    )

    assert result["dense_count"] == 2

    assert result["dense_results"] == [
        {"point_id": "a", "cosine_score": 0.85},
        {"point_id": "b", "cosine_score": 0.65},
    ]


def test_no_dense_results(engine):

    engine.client.search.return_value = []

    engine.reranker.predict.return_value = [
        2.0, 1.0
    ]

    result = engine.search(
        "Python skills"
    )

    assert result["dense_count"] == 0
    assert result["dense_results"] == []
    assert len(result["results"]) == 2

    assert all(
        chunk["cosine_score"] == pytest.approx(1.0)
        for chunk in result["results"]
    )


def test_zero_cosine_score_is_preserved(engine):

    engine.client.search.return_value[0].score = 0.0

    result = engine.search(
        "Python skills"
    )

    by_id = {
        chunk["point_id"]: chunk
        for chunk in result["results"]
    }

    assert by_id["a"]["cosine_score"] == 0.0
    assert by_id["c"]["cosine_score"] == pytest.approx(1.0)


def test_query_encoded_only_once(engine):

    engine.search("Python skills")

    engine.embedding_model.encode.assert_called_once_with(
        "Python skills",
        normalize_embeddings=True,
    )


def test_only_missing_vectors_retrieved(engine):

    engine.search("Python skills")

    engine.client.retrieve.assert_called_once()

    kwargs = engine.client.retrieve.call_args.kwargs

    assert kwargs["ids"] == ["c"]
    assert kwargs["with_vectors"] is True
    assert kwargs["with_payload"] is False


def test_no_retrieve_when_scores_available(engine):

    engine.bm25_search.return_value = ["a", "b"]

    engine.reranker.predict.return_value = [
        2.0, 1.0
    ]

    engine.search("Python skills")

    engine.client.retrieve.assert_not_called()


def test_multiple_missing_vectors_single_request(engine):

    engine.client.search.return_value = []

    engine.reranker.predict.return_value = [
        2.0, 1.0
    ]

    result = engine.search("Python skills")

    engine.client.retrieve.assert_called_once()

    kwargs = engine.client.retrieve.call_args.kwargs

    assert set(kwargs["ids"]) == {"a", "c"}

    assert all(
        chunk["cosine_score"] is not None
        for chunk in result["results"]
    )


def test_missing_qdrant_vector_rejected(engine):

    engine.client.retrieve.side_effect = None
    engine.client.retrieve.return_value = []

    with pytest.raises(
        RuntimeError,
        match="Missing Qdrant vector",
    ):

        engine.search("Python skills")


def test_invalid_vector_format_rejected(engine):

    engine.client.retrieve.side_effect = None

    engine.client.retrieve.return_value = [
        SimpleNamespace(
            id="c",
            vector=None,
        )
    ]

    with pytest.raises(
        ValueError,
        match="Invalid vector format",
    ):

        engine.search("Python skills")


def test_invalid_vector_dimensions_rejected(engine):

    engine.client.retrieve.side_effect = None

    engine.client.retrieve.return_value = [
        SimpleNamespace(
            id="c",
            vector=[0.1, 0.2, 0.3],
        )
    ]

    with pytest.raises(
        ValueError,
        match="Vector dimensions",
    ):

        engine.search("Python skills")


def test_empty_results_no_vector_retrieval(engine):

    engine.client.search.return_value = []
    engine.bm25_search.return_value = []

    result = engine.search("Python skills")

    assert result["results"] == []

    engine.client.retrieve.assert_not_called()


def test_reranking_order_preserved(engine):

    result = engine.search("Python skills")

    assert [
        chunk["point_id"]
        for chunk in result["results"]
    ] == ["c", "a", "b"]

    assert [
        chunk["rerank_score"]
        for chunk in result["results"]
    ] == [3.0, 2.0, 1.0]


def test_rrf_scores_preserved(engine):

    result = engine.search("Python skills")

    before = {
        chunk["point_id"]: chunk["rrf_score"]
        for chunk in result["before_reranking"]
    }

    for chunk in result["results"]:

        assert chunk["rrf_score"] == before[
            chunk["point_id"]
        ]


def test_only_final_chunks_enriched(engine):

    engine.search(
        "Python skills",
        top_k=1,
    )

    engine.client.retrieve.assert_called_once()

    assert (
        engine.client.retrieve.call_args.kwargs["ids"]
        == ["c"]
    )


def test_excluded_sparse_chunk_not_retrieved(engine):

    engine.reranker.predict.return_value = [
        3.0, 2.0, 1.0
    ]

    result = engine.search(
        "Python skills",
        top_k=1,
    )

    assert result["results"][0]["point_id"] == "a"

    engine.client.retrieve.assert_not_called()
