from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from app.schemas.chat import (
    QueryRequest,
    ChunkCitation,
    StreamEventDTO,
    QueryResponse,
    HealthCheckResponse,
)


# ==========================================
# 1. QueryRequest
# ==========================================

def test_valid_query():
    query = QueryRequest(
        prompt="Which career suits my Python skills?"
    )

    assert isinstance(query.session_id, UUID)
    assert query.top_k == 5
    assert query.filters is None


@pytest.mark.parametrize(
    "prompt",
    ["", "   ", "ab", "a" * 2001, None, 123],
)
def test_invalid_prompt(prompt):
    with pytest.raises(ValidationError):
        QueryRequest(prompt=prompt)


def test_missing_prompt():
    with pytest.raises(ValidationError):
        QueryRequest()


def test_prompt_whitespace_removed():
    query = QueryRequest(prompt="  Python skills  ")
    assert query.prompt == "Python skills"


def test_invalid_uuid():
    with pytest.raises(ValidationError):
        QueryRequest(
            prompt="Python skills",
            session_id="invalid-uuid",
        )


def test_valid_uuid():
    session_id = uuid4()

    query = QueryRequest(
        prompt="Python skills",
        session_id=str(session_id),
    )

    assert query.session_id == session_id


@pytest.mark.parametrize("top_k", [0, -1, 21])
def test_invalid_top_k(top_k):
    with pytest.raises(ValidationError):
        QueryRequest(
            prompt="Python skills",
            top_k=top_k,
        )


@pytest.mark.parametrize("top_k", [1, 5, 20])
def test_valid_top_k(top_k):
    query = QueryRequest(
        prompt="Python skills",
        top_k=top_k,
    )

    assert query.top_k == top_k


def test_unknown_field():
    with pytest.raises(ValidationError):
        QueryRequest(
            prompt="Python skills",
            unknown_field="invalid",
        )


def test_metadata_filters():
    query = QueryRequest(
        prompt="Python skills",
        filters={"source": "ESCO"},
    )

    assert query.filters == {"source": "ESCO"}


# ==========================================
# 2. ChunkCitation
# ==========================================

def make_citation(score):
    return ChunkCitation(
        chunk_id="chunk-001",
        document_id="http://data.europa.eu/esco/occupation/test",
        score=score,
        content_snippet="Python and SQL skills",
        metadata={"source": "ESCO"},
    )


def test_negative_rrf_score_rejected():
    with pytest.raises(ValidationError):
        make_citation(-4.18)


def test_rrf_score_above_one_rejected():
    with pytest.raises(ValidationError):
        make_citation(2.42)


@pytest.mark.parametrize("score", [0.0, 0.031, 1.0])
def test_valid_rrf_score(score):
    assert make_citation(score).score == score


@pytest.mark.parametrize(
    "score",
    [float("inf"), float("-inf"), float("nan")],
)
def test_invalid_citation_score(score):
    with pytest.raises(ValidationError):
        make_citation(score)


def test_citation_snippet_limit():
    with pytest.raises(ValidationError):
        ChunkCitation(
            chunk_id="chunk-001",
            document_id="esco-test",
            score=0.5,
            content_snippet="a" * 501,
        )


# ==========================================
# 3. StreamEventDTO
# ==========================================

@pytest.mark.parametrize(
    "event",
    ["status", "token", "sources", "done", "error"],
)
def test_valid_sse_event(event):
    result = StreamEventDTO(
        event=event,
        data={},
    )

    assert result.event == event


def test_invalid_sse_event():
    with pytest.raises(ValidationError):
        StreamEventDTO(
            event="unknown",
            data={},
        )


# ==========================================
# 4. QueryResponse
# ==========================================

def test_valid_query_response():
    response = QueryResponse(
        session_id=uuid4(),
        query="Python skills",
        response="Data analyst",
        citations=[make_citation(0.031)],
        latency_ms=1500.0,
    )

    assert response.response == "Data analyst"
    assert len(response.citations) == 1
    assert response.timestamp.tzinfo is not None


def test_negative_latency():
    with pytest.raises(ValidationError):
        QueryResponse(
            session_id=uuid4(),
            query="Python skills",
            response="Data analyst",
            latency_ms=-1,
        )


# ==========================================
# 5. HealthCheckResponse
# ==========================================

@pytest.mark.parametrize(
    "status",
    ["healthy", "degraded"],
)
def test_valid_health_status(status):
    health = HealthCheckResponse(
        status=status,
        services={
            "qdrant": True,
            "postgres": True,
            "ollama": True,
        },
    )

    assert health.status == status
    assert health.timestamp.tzinfo is not None


def test_invalid_health_status():
    with pytest.raises(ValidationError):
        HealthCheckResponse(
            status="unknown",
            services={},
        )
