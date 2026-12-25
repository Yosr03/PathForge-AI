import asyncio
import logging

from concurrent.futures import ThreadPoolExecutor
from functools import partial
from typing import Any
from uuid import UUID

from app.services.rag_engine import (
    RAGEngine,
    TOP_K,
    RERANK_TOP_N,
)

from app.services.rag_chunk_engine import ChunkRAGEngine
from app.services.citation_builder import build_citations
from app.core.retrieval_filters import validate_filters
from app.services.qdrant_async_search import retrieve_chunk_source

from app.services.qdrant_async_loader import (
    create_async_qdrant_client,
    load_occupation_points,
)

from app.services.rag_async_orchestrator import (
    AsyncHybridOrchestrator,
)


logger = logging.getLogger("pathforge.rag")


class AsyncRAGService:

    def __init__(self):

        self._engine = None
        self._chunk_engine = None
        self._client = None
        self._orchestrator = None

        self._executor = ThreadPoolExecutor(
            max_workers=1,
            thread_name_prefix="pathforge-rag",
        )

        self._lock = asyncio.Lock()
        self._closed = False

        self._initialize_task = None
        self._close_task = None
        self._operations = set()

    @property
    def ready(self):

        return (
            self._engine is not None
            and self._chunk_engine is not None
            and self._orchestrator is not None
            and not self._closed
        )

    async def _initialize_engine(self):

        logger.info("Initializing native async RAG...")

        loop = asyncio.get_running_loop()

        self._client = create_async_qdrant_client()

        points = await load_occupation_points(
            self._client
        )

        self._engine = await loop.run_in_executor(
            self._executor,
            partial(
                RAGEngine,
                connect_qdrant=False,
            ),
        )

        self._chunk_engine = await loop.run_in_executor(
            self._executor,
            partial(
                ChunkRAGEngine,
                engine=self._engine,
                points=points,
            ),
        )

        self._orchestrator = AsyncHybridOrchestrator(
            self._client,
            self._executor,
        )

        logger.info("Native async RAG ready.")

    async def initialize(self):

        async with self._lock:

            if self._closed:
                raise RuntimeError("RAG service is closed.")

            if self.ready:
                return

            if self._initialize_task is None:

                self._initialize_task = asyncio.create_task(
                    self._initialize_engine()
                )

            task = self._initialize_task

        await asyncio.shield(task)

        if self._closed:
            raise RuntimeError("RAG service is closed.")

    def _operation_finished(self, task):

        self._operations.discard(task)

        if not task.cancelled():
            task.exception()

    async def _execute(self, function, *args, **kwargs):

        async def operation():

            async with self._lock:

                if not self.ready:
                    raise RuntimeError(
                        "RAG service is not ready."
                    )

                return await function(*args, **kwargs)

        if not self.ready:
            raise RuntimeError("RAG service is not ready.")

        task = asyncio.create_task(operation())

        self._operations.add(task)

        task.add_done_callback(
            self._operation_finished
        )

        return await asyncio.shield(task)

    async def search(self, query: str) -> dict[str, Any]:

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query cannot be empty.")

        if not self.ready:
            raise RuntimeError("RAG service is not ready.")

        return await self._execute(
            self._orchestrator.search_occupations,
            self._engine,
            query,
        )

    async def _search_chunks(self, query, top_k, filters):

        result = await self._orchestrator.search_chunks(
            self._chunk_engine,
            query,
            top_k=top_k,
            filters=filters,
        )

        return {
            **result,
            "citations": build_citations(
                result["results"]
            ),
        }

    async def search_chunks(
        self,
        query: str,
        top_k: int = TOP_K,
        filters: dict[str, Any] | None = None,
    ) -> dict[str, Any]:

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query cannot be empty.")

        if type(top_k) is not int or not 1 <= top_k <= RERANK_TOP_N:
            raise ValueError(
                f"top_k must be between 1 and {RERANK_TOP_N}."
            )

        filters = validate_filters(filters)

        return await self._execute(
            self._search_chunks,
            query,
            top_k,
            filters,
        )

    def get_occupation_document(
        self,
        occupation_uri: str,
    ) -> dict[str, Any] | None:

        if not self.ready or self._engine is None:
            raise RuntimeError("RAG service is not ready.")

        document = self._engine.by_uri.get(occupation_uri)

        if document is None:
            return None

        return dict(document)

    async def get_source_chunk(
        self,
        chunk_id: UUID,
    ) -> dict[str, Any] | None:

        if not self.ready or self._client is None:
            raise RuntimeError("RAG service is not ready.")

        return await self._execute(
            retrieve_chunk_source,
            self._client,
            str(chunk_id),
        )

    async def _close_resources(self):

        try:

            if self._initialize_task is not None:

                try:

                    await asyncio.shield(
                        self._initialize_task
                    )

                except Exception:

                    logger.exception(
                        "RAG initialization failed."
                    )

            if self._operations:

                await asyncio.gather(
                    *tuple(self._operations),
                    return_exceptions=True,
                )

            async with self._lock:

                if self._client is not None:
                    await self._client.close()

        finally:

            self._client = None
            self._orchestrator = None
            self._chunk_engine = None
            self._engine = None

            await asyncio.to_thread(
                self._executor.shutdown,
                wait=True,
                cancel_futures=True,
            )

            logger.info("Native async RAG closed.")

    async def close(self):

        if self._close_task is None:

            self._closed = True

            self._close_task = asyncio.create_task(
                self._close_resources()
            )

        await asyncio.shield(self._close_task)
