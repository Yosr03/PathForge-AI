from unittest.mock import MagicMock

import pytest
from pydantic import ValidationError

from app.schemas.chat import QueryRequest

from app.services.rag_chunk_engine import (
    ChunkRAGEngine,
)


@pytest.fixture
def engine():

    instance = ChunkRAGEngine.__new__(
        ChunkRAGEngine
    )

    instance.chunks = {
        str(i): {
            "point_id": str(i),
            "uri": f"esco-test-{i}",
            "title": (
                "data analyst"
                if i == 24
                else "database developer"
            ),
            "chunk_index": 0,
            "source": "ESCO v1.2.1",
            "type": "occupation",
            "text": "Python and SQL skills",
        }
        for i in range(25)
    }

    instance.ids = list(instance.chunks)

    instance.bm25 = MagicMock()

    instance.bm25.get_scores.return_value = [
        float(25 - i)
        for i in range(25)
    ]

    instance.embedding_model = MagicMock()

    instance.embedding_model.encode.return_value.tolist.return_value = [
        0.1, 0.2
    ]

    instance.client = MagicMock()

    hit = MagicMock()
    hit.id = "24"
    hit.score = 0.85

    instance.client.search.return_value = [hit]

    instance.reranker = MagicMock()

    instance.reranker.predict.return_value = [
        2.42
    ]

    return instance


def test_request_valid_filters():

    request = QueryRequest(
        prompt="Python skills",
        filters={
            "title": " data analyst ",
            "chunk_index": 0,
        },
    )

    assert request.filters == {
        "title": "data analyst",
        "chunk_index": 0,
    }


@pytest.mark.parametrize(
    "filters",
    [
        {"country": "France"},
        {"title": 123},
        {"chunk_index": -1},
        {"type": "job_offer"},
        {"chunk_index": True},
    ],
)
def test_request_invalid_filters(filters):

    with pytest.raises(ValidationError):

        QueryRequest(
            prompt="Python skills",
            filters=filters,
        )


def test_request_without_filters():

    request = QueryRequest(
        prompt="Python skills"
    )

    assert request.filters is None


def test_dense_filters(engine):

    result = engine.dense_search(
        "Python skills",
        filters={"title": "data analyst"},
    )

    assert result == ["24"]

    kwargs = engine.client.search.call_args.kwargs

    conditions = {
        condition.key: condition.match.value
        for condition in kwargs["query_filter"].must
    }

    assert conditions == {
        "type": "occupation",
        "title": "data analyst",
    }


def test_bm25_filter_before_top20(engine):

    result = engine.bm25_search(
        "Python skills",
        filters={"title": "data analyst"},
    )

    assert result == ["24"]


def test_bm25_without_filters(engine):

    result = engine.bm25_search(
        "Python skills"
    )

    assert len(result) == 20
    assert "24" not in result


def test_bm25_no_matching_metadata(engine):

    result = engine.bm25_search(
        "Python skills",
        filters={"title": "unknown occupation"},
    )

    assert result == []


def test_bm25_type_filter(engine):

    result = engine.bm25_search(
        "Python skills",
        filters={"type": "occupation"},
    )

    assert len(result) == 20


def test_hybrid_search_with_filters(engine):

    result = engine.search(
        "Python skills",
        top_k=5,
        filters={"title": "data analyst"},
    )

    assert result["filters"] == {
        "title": "data analyst"
    }

    assert result["dense_count"] == 1
    assert result["bm25_count"] == 1
    assert result["fusion_count"] == 1

    assert len(result["results"]) == 1

    chunk = result["results"][0]

    assert chunk["point_id"] == "24"
    assert chunk["title"] == "data analyst"


def test_hybrid_search_invalid_filters(engine):

    with pytest.raises(ValueError):

        engine.search(
            "Python skills",
            filters={"country": "France"},
        )

    engine.client.search.assert_not_called()
    engine.bm25.get_scores.assert_not_called()


def test_hybrid_search_no_results(engine):

    engine.client.search.return_value = []

    result = engine.search(
        "Python skills",
        filters={"title": "unknown occupation"},
    )

    assert result["results"] == []
    assert result["fusion_count"] == 0

    engine.reranker.predict.assert_not_called()
