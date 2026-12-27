import json
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.core.dependencies import get_llm_service, get_rag_service
from app.main import app


def _make_mock_chunk(index: int = 0) -> dict:
    point_id = str(uuid4())
    return {
        "id": point_id,
        "point_id": point_id,
        "uri": f"http://esco.ec.europa.eu/esco/occupation/mock-{index}",
        "text": f"Mock chunk {index} content for testing.",
        "title": f"Mock Title {index}",
        "source": "ESCO",
        "type": "occupation",
        "chunk_index": index,
        "cosine_score": 0.95 - index * 0.01,
        "rrf_score": 0.03 - index * 0.001,
        "rerank_score": 0.9 - index * 0.05,
    }


class MockRAGService:
    def __init__(self):
        self.ready = True

    async def search_chunks(self, prompt: str, top_k: int, filters: dict | None = None):
        return {
            "results": [_make_mock_chunk(i) for i in range(min(top_k, 3))],
            "total_ms": 50.0,
        }

    async def get_source_chunk(self, chunk_id):
        return {
            "chunk_id": chunk_id,
            "document_id": "http://esco.ec.europa.eu/esco/occupation/mock-0",
            "content": "Source chunk full content.",
            "metadata": {
                "title": "Source Title",
                "source": "ESCO",
                "source_version": "1.2",
                "type": "occupation",
                "chunk_index": 0,
            },
        }

    def get_occupation_document(self, uri: str):
        return {
            "id": uri,
            "uri": uri,
            "title": "Mock Occupation",
            "source": "ESCO",
            "essential_skills": ["Python", "SQL"],
            "optional_skills": ["Docker"],
        }

    async def close(self):
        pass


class MockLLMService:
    def __init__(self):
        self.ready = True

    async def stream(self, prompt: str, documents: list):
        yield {"event": "token", "data": {"text": "Mock "}}
        yield {"event": "token", "data": {"text": "response"}}
        yield {
            "event": "done",
            "data": {
                "model": "mock-model",
                "generation_ms": 100.0,
                "ttft_ms": 20.0,
            },
        }

    async def close(self):
        pass


@pytest_asyncio.fixture
async def client():
    # Override FastAPI dependencies to avoid real DB/Qdrant/LLM connections
    app.dependency_overrides[get_rag_service] = lambda: MockRAGService()
    app.dependency_overrides[get_llm_service] = lambda: MockLLMService()

    mock_session = AsyncMock()
    mock_session_cm = MagicMock()
    mock_session_cm.__aenter__ = AsyncMock(return_value=mock_session)
    mock_session_cm.__aexit__ = AsyncMock(return_value=False)

    with (
        patch("app.api.chat.AsyncSessionLocal", return_value=mock_session_cm),
        patch(
            "app.api.chat.save_conversation",
            new=AsyncMock(return_value=uuid4()),
        ),
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac

    app.dependency_overrides.clear()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("dependency_healthy", "expected_status"),
    [(True, 200), (False, 503)],
)
async def test_health_endpoint(
    client, monkeypatch, dependency_healthy, expected_status
):
    monkeypatch.setattr(
        app.state,
        "rag_service",
        MockRAGService(),
        raising=False,
    )

    with (
        patch(
            "app.api.health.check_postgres",
            new_callable=AsyncMock,
            return_value=dependency_healthy,
        ),
        patch(
            "app.api.health.check_qdrant",
            new_callable=AsyncMock,
            return_value=dependency_healthy,
        ),
        patch(
            "app.api.health.check_ollama",
            new_callable=AsyncMock,
            return_value=dependency_healthy,
        ),
    ):
        response = await client.get("/health")

    assert response.status_code == expected_status

    data = response.json()

    assert data["status"] == ("healthy" if dependency_healthy else "degraded")
    assert data["services"]["api"] is True
    assert data["services"]["rag"] is True

    for service in ("postgresql", "qdrant", "ollama"):
        assert data["services"][service] is dependency_healthy


@pytest.mark.asyncio
async def test_chat_sync(client):
    response = await client.post(
        "/api/v1/chat/sync", json={"prompt": "Test query", "top_k": 3}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["response"] == "Mock response"
    assert len(data["citations"]) > 0


@pytest.mark.asyncio
async def test_chat_stream(client):
    async with client.stream(
        "POST", "/api/v1/chat/stream", json={"prompt": "Test query", "top_k": 3}
    ) as response:
        assert response.status_code == 200
        events = []
        async for line in response.aiter_lines():
            if line.startswith("data: "):
                events.append(json.loads(line[6:]))
        assert len(events) >= 2
        assert any(e.get("type") == "token" for e in events)
        assert any(e.get("type") == "done" for e in events)


@pytest.mark.asyncio
async def test_sources_endpoint(client):
    chunk_id = uuid4()
    response = await client.get(f"/api/v1/sources/{chunk_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["chunk_id"] == str(chunk_id)


@pytest.mark.asyncio
async def test_skill_gap_endpoint(client):
    response = await client.post(
        "/api/v1/profile/skill-gap",
        json={"occupation_uri": "http://test", "skills": ["Python"]},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["occupation_title"] == "Mock Occupation"
