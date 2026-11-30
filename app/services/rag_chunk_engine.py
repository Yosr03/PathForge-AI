import time
from concurrent.futures import ThreadPoolExecutor

from rank_bm25 import BM25Okapi

from app.core.vector_similarity import cosine_similarity
from app.core.retrieval_filters import (
    validate_filters,
    build_qdrant_filter,
    matches_filters,
)

from app.services.rag_engine import (
    RAGEngine,
    tokenize,
    COLLECTION,
    RRF_K,
    CANDIDATES,
    RERANK_TOP_N,
    TOP_K
)


class ChunkRAGEngine:

    def __init__(self, engine=None, points=None):

        self.engine = engine if engine is not None else RAGEngine()

        self.client = self.engine.client
        self.embedding_model = self.engine.embedding_model
        self.reranker = self.engine.reranker

        print("Chargement des chunks Qdrant...")

        self.chunks = {}

        if points is None:

            if self.client is None:
                raise RuntimeError(
                    "Qdrant client or preloaded points required."
                )

            points = self.iter_qdrant_points()

        for point in points:

            payload = point.payload or {}

            if payload.get("type") != "occupation":
                continue

            pid = str(point.id)

            self.chunks[pid] = {
                "point_id": pid,
                "uri": payload["occupation_uri"],
                "title": payload["title"],
                "chunk_index": payload["chunk_index"],
                "text": payload["text"],
                "source": payload.get("source", ""),
                "type": payload.get("type"),
            }

        if not self.chunks:
            raise ValueError(
                "No occupation chunks available."
            )

        self.ids = sorted(self.chunks)

        print("Chunks charges :", len(self.ids))

        print("Construction BM25 sur les chunks...")

        self.bm25 = BM25Okapi([
            tokenize(self.chunks[pid]["text"])
            for pid in self.ids
        ])

        print("CHUNK RAG ENGINE READY")


    def iter_qdrant_points(self):

        offset = None

        while True:

            points, offset = self.client.scroll(
                collection_name=COLLECTION,
                limit=256,
                offset=offset,
                with_payload=True,
                with_vectors=False,
            )

            yield from points

            if offset is None:
                break

    def encode_query(self, query):

        return self.embedding_model.encode(
            query,
            normalize_embeddings=True
        ).tolist()

    def dense_search_details(
        self,
        query,
        filters=None,
        query_vector=None,
    ):

        vector = (
            self.encode_query(query)
            if query_vector is None
            else query_vector
        )

        hits = self.client.search(
            collection_name=COLLECTION,
            query_vector=vector,
            query_filter=build_qdrant_filter(filters),
            limit=CANDIDATES,
            with_payload=False
        )

        return [
            {
                "point_id": str(hit.id),
                "cosine_score": float(hit.score),
            }
            for hit in hits
        ]

    def dense_search(self, query, filters=None):

        return [
            row["point_id"]
            for row in self.dense_search_details(
                query, filters
            )
        ]


    def dense_search_with_vector(
        self,
        query,
        filters=None,
    ):

        vector = self.encode_query(query)

        details = self.dense_search_details(
            query,
            filters,
            query_vector=vector,
        )

        return details, vector

    def complete_cosine_scores(
        self,
        chunks,
        query_vector,
    ):

        missing_ids = self.missing_cosine_ids(chunks)

        if not missing_ids:
            return chunks

        points = self.client.retrieve(
            collection_name=COLLECTION,
            ids=missing_ids,
            with_payload=False,
            with_vectors=True,
        )

        return self.apply_cosine_scores(
            chunks,
            query_vector,
            points,
        )

    @staticmethod
    def missing_cosine_ids(chunks):

        return list(dict.fromkeys(
            chunk["point_id"]
            for chunk in chunks
            if chunk["cosine_score"] is None
        ))

    def apply_cosine_scores(
        self,
        chunks,
        query_vector,
        points,
    ):

        missing_ids = self.missing_cosine_ids(chunks)

        if not missing_ids:
            return chunks

        vectors = {
            str(point.id): point.vector
            for point in points
        }

        calculated_scores = {}

        for pid in missing_ids:

            if pid not in vectors:
                raise RuntimeError(
                    f"Missing Qdrant vector for chunk {pid}."
                )

            vector = vectors[pid]

            if not isinstance(vector, list):
                raise ValueError(
                    f"Invalid vector format for chunk {pid}."
                )

            calculated_scores[pid] = cosine_similarity(
                query_vector,
                vector,
            )

        return [
            {
                **chunk,
                "cosine_score": (
                    calculated_scores[chunk["point_id"]]
                    if chunk["cosine_score"] is None
                    else chunk["cosine_score"]
                ),
            }
            for chunk in chunks
        ]

    def bm25_search(self, query, filters=None):

        scores = self.bm25.get_scores(
            tokenize(query)
        )

        validated = validate_filters(filters)

        eligible = [
            i
            for i, pid in enumerate(self.ids)
            if matches_filters(
                self.chunks[pid],
                validated
            )
        ]

        indices = sorted(
            eligible,
            key=lambda i: (-float(scores[i]), i)
        )

        return [
            self.ids[i]
            for i in indices[:CANDIDATES]
            if scores[i] > 0
        ]


    def rrf_fusion(self, dense, sparse):

        fused = {}

        for ranking in (dense, sparse):

            for rank, pid in enumerate(ranking, start=1):

                fused[pid] = (
                    fused.get(pid, 0.0)
                    + 1.0 / (RRF_K + rank)
                )

        ranked = sorted(
            fused.items(),
            key=lambda item: (-item[1], item[0])
        )

        return ranked[:RERANK_TOP_N]


    def rerank(self, query, candidates, top_k=TOP_K):

        if not candidates:
            return []

        pairs = [
            (
                query,
                self.chunks[pid]["text"]
            )
            for pid, _ in candidates
        ]

        scores = self.reranker.predict(
            pairs,
            batch_size=8,
            show_progress_bar=False
        )

        ranked = sorted(
            zip(candidates, scores),
            key=lambda item: (
                -float(item[1]),
                item[0][0]
            )
        )

        return [
            {
                **self.chunks[pid],
                "rrf_score": float(rrf_score),
                "rerank_score": float(score)
            }
            for (pid, rrf_score), score in ranked[:top_k]
        ]


    def search(self, query, top_k=TOP_K, filters=None):

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Empty query")

        if (
            type(top_k) is not int
            or not 1 <= top_k <= RERANK_TOP_N
        ):
            raise ValueError(
                f"top_k must be between 1 and {RERANK_TOP_N}."
            )

        validated_filters = validate_filters(filters)

        start = time.perf_counter()

        with ThreadPoolExecutor(max_workers=2) as executor:

            dense_future = executor.submit(
                self.dense_search_with_vector, query, validated_filters
            )

            sparse_future = executor.submit(
                self.bm25_search, query, validated_filters
            )

            dense_details, query_vector = dense_future.result()

            dense = [
                row["point_id"]
                for row in dense_details
            ]
            sparse = sparse_future.result()

        cosine_scores = {
            row["point_id"]: row["cosine_score"]
            for row in dense_details
        }

        hybrid = self.rrf_fusion(dense, sparse)

        before = [
            {
                **self.chunks[pid],
                "rrf_score": float(score),
                "cosine_score": cosine_scores.get(pid)
            }
            for pid, score in hybrid
        ]

        after = self.rerank(query, hybrid, top_k=top_k)

        after = [
            {
                **chunk,
                "cosine_score": cosine_scores.get(
                    chunk["point_id"]
                ),
            }
            for chunk in after
        ]

        after = self.complete_cosine_scores(
            after,
            query_vector,
        )

        return {
            "query": query,
            "mode": "chunk",
            "top_k": top_k,
            "filters": validated_filters,
            "dense_count": len(dense),
            "dense_results": dense_details,
            "bm25_count": len(sparse),
            "fusion_count": len(hybrid),
            "before_reranking": before,
            "results": after,
            "total_ms": round(
                (time.perf_counter() - start) * 1000,
                2
            )
        }
