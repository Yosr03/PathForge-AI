import re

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


async def retrieve_chunk_source(
    client: AsyncQdrantClient,
    chunk_id: str,
):
    """Retrieve the original payload without transferring vectors."""

    points = await client.retrieve(
        collection_name=COLLECTION,
        ids=[chunk_id],
        with_payload=True,
        with_vectors=False,
    )

    if not points:
        return None

    if len(points) != 1 or str(points[0].id) != chunk_id:
        raise RuntimeError("Unexpected Qdrant retrieval result.")

    point = points[0]
    payload = point.payload or {}

    if payload.get("type") != "occupation":
        return None

    source = payload.get("source")

    version_match = (
        re.fullmatch(
            r"ESCO\s+v?([0-9]+(?:\.[0-9]+)+)",
            source,
            flags=re.IGNORECASE,
        )
        if isinstance(source, str)
        else None
    )

    return {
        "chunk_id": str(point.id),
        "document_id": payload.get("occupation_uri"),
        "content": payload.get("text"),
        "metadata": {
            "title": payload.get("title"),
            "source": source,
            "source_version": (
                version_match.group(1)
                if version_match
                else None
            ),
            "type": payload.get("type"),
            "chunk_index": payload.get("chunk_index"),
        },
    }
