import asyncio
import time

from functools import partial

from app.core.retrieval_filters import validate_filters

from app.services.rag_engine import (
    COLLECTION,
    CANDIDATES,
    RRF_K,
    RERANK_TOP_N,
    TOP_K,
)

from app.services.qdrant_async_search import (
    search_chunk_vectors,
    search_occupation_vectors,
    retrieve_chunk_vectors,
)


class AsyncHybridOrchestrator:

    def __init__(self, client, executor):

        self.client = client
        self.executor = executor

    async def cpu(self, function, *args, **kwargs):

        loop = asyncio.get_running_loop()

        return await loop.run_in_executor(
            self.executor,
            partial(function, *args, **kwargs),
        )

    async def parallel(self, dense, sparse):

        tasks = [
            asyncio.create_task(dense),
            asyncio.create_task(sparse),
        ]

        try:
            return await asyncio.gather(*tasks)

        except BaseException:

            await asyncio.gather(
                *tasks,
                return_exceptions=True,
            )

            raise

    async def search_chunks(
        self,
        engine,
        query,
        top_k=TOP_K,
        filters=None,
    ):

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Empty query")

        if type(top_k) is not int or not 1 <= top_k <= RERANK_TOP_N:
            raise ValueError("Invalid top_k")

        filters = validate_filters(filters)

        start = time.perf_counter()

        async def dense_search():

            vector = await self.cpu(
                engine.encode_query,
                query,
            )

            details = await search_chunk_vectors(
                self.client,
                vector,
                filters,
            )

            return details, vector

        dense_output, sparse = await self.parallel(
            dense_search(),
            self.cpu(
                engine.bm25_search,
                query,
                filters,
            ),
        )

        dense_details, vector = dense_output

        dense = [
            row["point_id"]
            for row in dense_details
        ]

        cosine_scores = {
            row["point_id"]: row["cosine_score"]
            for row in dense_details
        }

        hybrid = await self.cpu(
            engine.rrf_fusion,
            dense,
            sparse,
        )

        before = [
            {
                **engine.chunks[pid],
                "rrf_score": float(score),
                "cosine_score": cosine_scores.get(pid),
            }
            for pid, score in hybrid
        ]

        after = await self.cpu(
            engine.rerank,
            query,
            hybrid,
            top_k=top_k,
        )

        after = [
            {
                **chunk,
                "cosine_score": cosine_scores.get(
                    chunk["point_id"]
                ),
            }
            for chunk in after
        ]

        missing_ids = engine.missing_cosine_ids(after)

        if missing_ids:

            points = await retrieve_chunk_vectors(
                self.client,
                missing_ids,
            )

            after = await self.cpu(
                engine.apply_cosine_scores,
                after,
                vector,
                points,
            )

        return {
            "query": query,
            "mode": "chunk",
            "top_k": top_k,
            "filters": filters,
            "dense_count": len(dense),
            "dense_results": dense_details,
            "bm25_count": len(sparse),
            "fusion_count": len(hybrid),
            "before_reranking": before,
            "results": after,
            "total_ms": round(
                (time.perf_counter() - start) * 1000,
                2,
            ),
        }

    async def search_occupations(self, engine, query):

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Empty query")

        start_total = time.perf_counter()

        dense_timings = {}

        async def dense_search():

            start = time.perf_counter()

            vector = await self.cpu(
                engine.encode_query,
                query,
            )

            dense_timings["embedding"] = round(
                (time.perf_counter() - start) * 1000,
                2,
            )

            qdrant_start = time.perf_counter()

            hits = await search_occupation_vectors(
                self.client,
                vector,
            )

            dense_timings["qdrant"] = round(
                (time.perf_counter() - qdrant_start) * 1000,
                2,
            )

            dedup_start = time.perf_counter()

            details = await self.cpu(
                engine.deduplicate_hits,
                hits,
            )

            dense_timings["deduplication"] = round(
                (time.perf_counter() - dedup_start) * 1000,
                2,
            )

            return details, (
                time.perf_counter() - start
            ) * 1000

        async def sparse_search():

            start = time.perf_counter()

            result = await self.cpu(
                engine.bm25_search,
                query,
            )

            return result, (
                time.perf_counter() - start
            ) * 1000

        start_parallel = time.perf_counter()

        dense_output, sparse_output = await self.parallel(
            dense_search(),
            sparse_search(),
        )

        dense_details, dense_ms = dense_output
        sparse, bm25_ms = sparse_output

        parallel_ms = (
            time.perf_counter() - start_parallel
        ) * 1000

        dense = [
            row["uri"]
            for row in dense_details
        ]

        start = time.perf_counter()

        hybrid = await self.cpu(
            engine.rrf_fusion,
            dense,
            sparse,
        )

        rrf_ms = (time.perf_counter() - start) * 1000

        start = time.perf_counter()

        reranked = await self.cpu(
            engine.rerank,
            query,
            hybrid,
        )

        rerank_ms = (time.perf_counter() - start) * 1000

        return {
            "query": query,
            "configuration": {
                "collection": COLLECTION,
                "dense_top_n": CANDIDATES,
                "bm25_top_n": CANDIDATES,
                "rrf_k": RRF_K,
                "rerank_top_n": RERANK_TOP_N,
                "final_top_k": TOP_K,
            },
            "dense_results": dense_details,
            "before_reranking": [
                {
                    "uri": uri,
                    "title": engine.by_uri[uri]["title"],
                }
                for uri in hybrid[:TOP_K]
                if uri in engine.by_uri
            ],
            "results": reranked,
            "timings_ms": {
                "dense": round(dense_ms, 2),
                **dense_timings,
                "bm25": round(bm25_ms, 2),
                "parallel_retrieval": round(parallel_ms, 2),
                "rrf": round(rrf_ms, 2),
                "reranking": round(rerank_ms, 2),
                "total": round(
                    (time.perf_counter() - start_total) * 1000,
                    2,
                ),
            },
        }
