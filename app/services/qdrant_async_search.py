from qdrant_client import AsyncQdrantClient

from app.services.rag_engine import (
    COLLECTION,
    CANDIDATES,
    DENSE_CHUNKS,
)

from app.core.retrieval_filters import (
    build_qdrant_filter,
)


async def search_chunk_vectors(
    client: AsyncQdrantClient,
    query_vector,
    filters=None,
):

    hits = await client.search(
        collection_name=COLLECTION,
        query_vector=query_vector,
        query_filter=build_qdrant_filter(filters),
        limit=CANDIDATES,
        with_payload=False,
    )

    return [
        {
            "point_id": str(hit.id),
            "cosine_score": float(hit.score),
        }
        for hit in hits
    ]


async def search_occupation_vectors(
    client: AsyncQdrantClient,
    query_vector,
):

    return await client.search(
        collection_name=COLLECTION,
        query_vector=query_vector,
        query_filter=build_qdrant_filter(None),
        limit=DENSE_CHUNKS,
        with_payload=True,
    )


async def retrieve_chunk_vectors(
    client: AsyncQdrantClient,
    point_ids,
):

    unique_ids = list(dict.fromkeys(point_ids))

    if not unique_ids:
        return []

    return await client.retrieve(
        collection_name=COLLECTION,
        ids=unique_ids,
        with_payload=False,
        with_vectors=True,
    )
