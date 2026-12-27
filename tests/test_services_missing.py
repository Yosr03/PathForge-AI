from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from app.models.chat import ChatMessage
from app.schemas.chat import QueryRequest
from app.services.chat_repository import save_conversation
from app.services.citation_builder import build_citations
from app.services.context_manager import select_context
from app.services.rag_async_orchestrator import AsyncHybridOrchestrator
from app.services.skill_gap_service import calculate_skill_gap


def test_calculate_skill_gap():
    occupation = {
        "id": "test-occupation-id",
        "uri": "http://esco.ec.europa.eu/esco/occupation/test",
        "title": "Data Scientist",
        "source": "ESCO",
        "essential_skills": ["Python", "SQL", "Machine Learning"],
        "optional_skills": ["Docker", "Kubernetes"],
    }
    user_skills = ["Python", "Machine Learning"]

    result = calculate_skill_gap(occupation, user_skills)

    assert result.occupation_uri == "test-occupation-id"
    assert result.occupation_title == "Data Scientist"
    assert "sql" in [s.lower() for s in result.essential.not_declared]


def test_build_citations():
    point_id = str(uuid4())
    documents = [
        {
            "id": point_id,
            "point_id": point_id,
            "uri": "http://esco.ec.europa.eu/esco/occupation/test",
            "text": "Test text",
            "title": "Test Title",
            "source": "ESCO",
            "type": "occupation",
            "chunk_index": 0,
            "cosine_score": 0.9,
            "rrf_score": 0.03,
            "rerank_score": 0.85,
        }
    ]
    citations = build_citations(documents)
    assert len(citations) == 1
    assert citations[0].chunk_id == point_id


def test_select_context():
    chunks = [{"text": f"Chunk {i}", "score": 0.9 - i * 0.1} for i in range(10)]
    selected = select_context("Test query", chunks)
    assert len(selected) == 5
    assert [doc["text"] for doc in selected] == [f"Chunk {i}" for i in range(5)]


@pytest.mark.asyncio
async def test_chat_repository_save_conversation():
    mock_session = AsyncMock()
    mock_begin_cm = MagicMock()
    mock_begin_cm.__aenter__ = AsyncMock(return_value=None)
    mock_begin_cm.__aexit__ = AsyncMock(return_value=False)
    mock_session.begin = MagicMock(return_value=mock_begin_cm)
    mock_session.add = MagicMock()
    mock_session.flush = AsyncMock()

    user_id = uuid4()
    query = QueryRequest(prompt="Test prompt", top_k=3)
    point_id = str(uuid4())
    documents = [
        {
            "id": point_id,
            "point_id": point_id,
            "uri": "http://esco.ec.europa.eu/esco/occupation/test",
            "text": "Test document",
            "title": "Test Title",
            "source": "ESCO",
            "chunk_index": 0,
            "cosine_score": 0.95,
            "rrf_score": 0.03,
            "rerank_score": 0.9,
        }
    ]

    message_id = await save_conversation(
        session=mock_session,
        query=query,
        response="Test response",
        documents=documents,
        retrieval_ms=100.0,
        latency_ms=200.0,
        ttft_ms=50.0,
        generation={"model": "gemma2:2b", "generation_ms": 150.0},
        user_id=user_id,
    )

    assert message_id is not None
    assert mock_session.add.called

    messages = [
        call.args[0]
        for call in mock_session.add.call_args_list
        if isinstance(call.args[0], ChatMessage)
    ]

    assert len(messages) == 1
    assert messages[0].user_id == user_id
    assert messages[0].id == message_id


@pytest.mark.asyncio
async def test_rag_async_orchestrator_search_chunks():
    mock_client = MagicMock()
    mock_client.scroll = AsyncMock(return_value=([], None))
    mock_client.search = AsyncMock(return_value=[])

    mock_engine = MagicMock()
    mock_engine.encode_query = MagicMock(return_value=[0.1, 0.2])
    mock_engine.bm25_search = MagicMock(return_value=[])
    mock_engine.rrf_fusion = MagicMock(return_value=[])
    mock_engine.rerank = MagicMock(return_value=[])
    mock_engine.missing_cosine_ids = MagicMock(return_value=[])
    mock_engine.chunks = {}

    orchestrator = AsyncHybridOrchestrator(client=mock_client, executor=None)

    with patch(
        "app.services.rag_async_orchestrator.search_chunk_vectors",
        new=AsyncMock(return_value=[]),
    ):
        result = await orchestrator.search_chunks(
            mock_engine, "Test query", top_k=5, filters=None
        )

    assert "results" in result
    assert "total_ms" in result
