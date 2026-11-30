import json
from copy import deepcopy

import pytest

from app.schemas.chat import ChunkCitation

from app.services.citation_builder import (
    build_citation,
    build_citations,
)


@pytest.fixture
def chunk():

    return {
        "point_id": "cad0425a-f24c-5fef-be66-c506e448f799",
        "uri": (
            "http://data.europa.eu/esco/occupation/"
            "d3edb8f8-3a06-47a0-8fb9-9b212c006aa2"
        ),
        "title": "data analyst",
        "text": "Python, SQL and data visualization skills.",
        "source": "ESCO v1.2.1",
        "type": "occupation",
        "chunk_index": 0,
        "cosine_score": 0.82,
        "rrf_score": 0.031,
        "rerank_score": -3.654478,
    }


def test_build_citation(chunk):

    citation = build_citation(chunk)

    assert isinstance(citation, ChunkCitation)

    assert citation.chunk_id == chunk["point_id"]
    assert citation.document_id == chunk["uri"]
    assert citation.score == chunk["rrf_score"]
    assert citation.content_snippet == chunk["text"]


def test_metadata_preserved(chunk):

    citation = build_citation(chunk)

    assert citation.metadata == {
        "title": chunk["title"],
        "source": chunk["source"],
        "type": chunk["type"],
        "chunk_index": chunk["chunk_index"],
        "cosine_score": chunk["cosine_score"],
        "rrf_score": chunk["rrf_score"],
        "rerank_score": chunk["rerank_score"],
    }


def test_negative_rerank_score(chunk):

    chunk["rerank_score"] = -8.5

    citation = build_citation(chunk)
    assert citation.score == chunk["rrf_score"]
    assert citation.metadata["rerank_score"] == -8.5


def test_missing_cosine_score(chunk):

    chunk["cosine_score"] = None

    citation = build_citation(chunk)

    assert citation.metadata["cosine_score"] is None


def test_zero_cosine_score(chunk):

    chunk["cosine_score"] = 0.0

    citation = build_citation(chunk)

    assert citation.metadata["cosine_score"] == 0.0


def test_snippet_truncation(chunk):

    chunk["text"] = "A" * 1200

    citation = build_citation(chunk)

    assert len(citation.content_snippet) == 500
    assert citation.content_snippet == chunk["text"][:500]
    assert len(chunk["text"]) == 1200


def test_original_chunk_not_modified(chunk):

    original = deepcopy(chunk)

    build_citation(chunk)

    assert chunk == original


def test_invalid_uuid(chunk):

    chunk["point_id"] = "invalid-id"

    with pytest.raises(ValueError):
        build_citation(chunk)


@pytest.mark.parametrize(
    "field",
    ["uri", "text"],
)
def test_empty_required_field(chunk, field):

    chunk[field] = "   "

    with pytest.raises(ValueError):
        build_citation(chunk)


@pytest.mark.parametrize(
    "field,value",
    [
        ("rerank_score", float("nan")),
        ("rerank_score", float("inf")),
        ("rrf_score", float("inf")),
        ("rrf_score", -0.1),
        ("rrf_score", 0.0),
        ("cosine_score", float("nan")),
        ("cosine_score", 1.5),
        ("cosine_score", -1.5),
        ("rerank_score", "0.5"),
        ("cosine_score", True),
    ],
)
def test_invalid_scores(chunk, field, value):

    chunk[field] = value

    with pytest.raises(ValueError):
        build_citation(chunk)


def test_empty_citations():

    assert build_citations([]) == []


def test_citations_preserve_order(chunk):

    second = deepcopy(chunk)

    second["point_id"] = (
        "2ba05784-165b-5394-b92b-8c992cabb5fd"
    )

    second["chunk_index"] = 1
    second["rerank_score"] = -6.82

    citations = build_citations(
        [chunk, second]
    )

    assert len(citations) == 2

    assert citations[0].chunk_id == chunk["point_id"]
    assert citations[1].chunk_id == second["point_id"]

    assert (
        citations[0].document_id
        == citations[1].document_id
    )


def test_duplicate_chunk_rejected(chunk):

    with pytest.raises(
        ValueError,
        match="Duplicate chunk ID",
    ):
        build_citations([chunk, chunk])


def test_json_serialization(chunk):

    citation = build_citation(chunk)

    payload = json.loads(
        citation.model_dump_json()
    )

    assert payload["chunk_id"] == chunk["point_id"]
    assert payload["score"] == chunk["rrf_score"]
    assert payload["metadata"]["rerank_score"] == chunk["rerank_score"]
    assert payload["metadata"]["cosine_score"] == 0.82


def test_nullable_cosine_json(chunk):

    chunk["cosine_score"] = None

    citation = build_citation(chunk)

    payload = json.loads(
        citation.model_dump_json()
    )

    assert payload["metadata"]["cosine_score"] is None


def test_missing_required_metadata(chunk):

    del chunk["source"]

    with pytest.raises(KeyError):
        build_citation(chunk)
