import json

from unittest.mock import patch

import pytest

from app.services import rag_engine
from app.services.rag_engine import RAGEngine, COLLECTION


@pytest.fixture
def dependencies(tmp_path):

    corpus = tmp_path / "esco_test.json"

    corpus.write_text(
        json.dumps([
            {
                "id": "esco-test-uri",
                "title": "data analyst",
                "text": "Python and SQL skills",
            }
        ]),
        encoding="utf-8",
    )

    with (
        patch.object(
            rag_engine, "DATA_FILE", corpus
        ),
        patch.object(
            rag_engine, "SentenceTransformer"
        ) as embedding,
        patch.object(
            rag_engine, "CrossEncoder"
        ) as reranker,
        patch.object(
            rag_engine, "QdrantClient"
        ) as qdrant,
    ):

        yield embedding, reranker, qdrant


def test_historical_constructor(dependencies):

    embedding, reranker, qdrant = dependencies

    engine = RAGEngine()

    embedding.assert_called_once()
    reranker.assert_called_once()

    qdrant.assert_called_once_with(
        url="http://localhost:6333"
    )

    engine.client.get_collection.assert_called_once_with(
        COLLECTION
    )


def test_constructor_without_network(dependencies):

    embedding, reranker, qdrant = dependencies

    engine = RAGEngine(connect_qdrant=False)

    assert engine.client is None

    qdrant.assert_not_called()

    embedding.assert_called_once()
    reranker.assert_called_once()


def test_local_resources_available(dependencies):

    engine = RAGEngine(connect_qdrant=False)

    assert len(engine.documents) == 1
    assert "esco-test-uri" in engine.by_uri

    assert engine.bm25 is not None
    assert engine.embedding_model is not None
    assert engine.reranker is not None


def test_explicit_historical_connection(dependencies):

    _, _, qdrant = dependencies

    engine = RAGEngine(connect_qdrant=True)

    assert engine.client is qdrant.return_value

    engine.client.get_collection.assert_called_once_with(
        COLLECTION
    )


def test_connection_failure_cleanup(dependencies):

    _, _, qdrant = dependencies

    client = qdrant.return_value

    client.get_collection.side_effect = RuntimeError(
        "Qdrant unavailable"
    )

    with pytest.raises(
        RuntimeError,
        match="Qdrant unavailable",
    ):

        RAGEngine()

    client.close.assert_called_once()
