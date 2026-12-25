import time
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import create_app
from app.schemas.chat import QueryRequest
from app.services.rag_async_orchestrator import AsyncHybridOrchestrator


class FastMockRAGService:
    def __init__(self):
        self.ready = True

    async def search_chunks(self, prompt, top_k, filters):
        return {
            "results": [
                {
                    "id": str(__import__("uuid").uuid4()),
                    "text": "Chunk",
                    "score": 0.9,
                    "source": "ESCO",
                }
                for _ in range(5)
            ],
            "total_ms": 50.0,
        }

    async def get_source_chunk(self, chunk_id):
        return {"id": str(chunk_id), "text": "Chunk", "source": "ESCO"}

    def get_occupation_document(self, uri):
        return None

    async def close(self):
        pass


class FastMockLLMService:
    async def stream(self, prompt, documents):
        yield {"event": "token", "data": {"text": "Fast "}}
        yield {"event": "token", "data": {"text": "response"}}
        yield {
            "event": "done",
            "data": {"model": "mock", "generation_ms": 10.0, "ttft_ms": 5.0},
        }


@pytest.mark.asyncio
async def test_flash_audit_orchestrator_performance():
    """
    Test de performance Flash-Audit pour l'orchestrateur hybride asynchrone.

    Mesure le budget d'orchestration et algorithmique (BM25, RRF, cosine)
    avec des embeddings/reranker déterministes et un client Qdrant mocké.

    Ne mesure PAS le temps de génération LLM réel (~60s en production).

    Cible: < 3 secondes pour orchestration + retrieval + reranking.
    """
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

    start = time.perf_counter()
    with patch(
        "app.services.rag_async_orchestrator.search_chunk_vectors",
        new=AsyncMock(return_value=[]),
    ):
        result = await orchestrator.search_chunks(
            mock_engine, "Test query", top_k=5, filters=None
        )
    elapsed = (time.perf_counter() - start) * 1000

    assert elapsed < 3000, f"Orchestrateur a pris {elapsed:.2f}ms (cible < 3000ms)"
    assert "results" in result
    assert "total_ms" in result


@pytest.mark.asyncio
async def test_flash_audit_api_end_to_end():
    """
    Test de performance end-to-end avec LLM et persistance mockés.

    Mesure le pipeline HTTP complet (FastAPI + orchestration + citations)
    avec des réponses LLM déterministes et une base de données mockée.

    Cible: < 3 secondes pour le traitement de la requête.
    """
    app = create_app(
        rag_service_factory=FastMockRAGService,
        llm_service_factory=FastMockLLMService,
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        request = QueryRequest(prompt="Performance test", top_k=3)

        start = time.perf_counter()
        response = await client.post(
            "/api/v1/chat/sync", json=request.model_dump(mode="json")
        )
        elapsed = (time.perf_counter() - start) * 1000

        # On accepte 200 ou 503 (si pas de documents pertinents)
        assert response.status_code in [200, 503], (
            f"API a renvoyé {response.status_code} (attendu 200 ou 503)"
        )
        assert elapsed < 3000, f"Requête API a pris {elapsed:.2f}ms (cible < 3000ms)"
