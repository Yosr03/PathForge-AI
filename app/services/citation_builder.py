import math
from typing import Any
from uuid import UUID

from app.schemas.chat import ChunkCitation


MAX_SNIPPET_LENGTH = 500


def validate_score(
    value: Any,
    name: str,
) -> float:

    if type(value) not in (int, float):
        raise ValueError(
            f"{name} must be numeric."
        )

    value = float(value)

    if not math.isfinite(value):
        raise ValueError(
            f"{name} must be finite."
        )

    return value


def build_citation(
    chunk: dict[str, Any],
) -> ChunkCitation:

    chunk_id = str(
        UUID(str(chunk["point_id"]))
    )

    document_id = chunk["uri"]
    text = chunk["text"]

    if not isinstance(document_id, str) or not document_id.strip():
        raise ValueError(
            "Document ID cannot be empty."
        )

    if not isinstance(text, str) or not text.strip():
        raise ValueError(
            "Chunk text cannot be empty."
        )

    rerank_score = validate_score(
        chunk["rerank_score"],
        "rerank_score",
    )

    rrf_score = validate_score(
        chunk["rrf_score"],
        "rrf_score",
    )

    if rrf_score <= 0:
        raise ValueError(
            "RRF score must be positive."
        )

    cosine_score = chunk["cosine_score"]

    if cosine_score is not None:

        cosine_score = validate_score(
            cosine_score,
            "cosine_score",
        )

        if not -1.000001 <= cosine_score <= 1.000001:
            raise ValueError(
                "Invalid cosine score."
            )

    return ChunkCitation(
        chunk_id=chunk_id,
        document_id=document_id,
        score=rrf_score,
        content_snippet=text[:MAX_SNIPPET_LENGTH],
        metadata={
            "title": chunk["title"],
            "source": chunk["source"],
            "type": chunk["type"],
            "chunk_index": chunk["chunk_index"],
            "cosine_score": cosine_score,
            "rrf_score": rrf_score,
            "rerank_score": rerank_score,
        },
    )


def build_citations(
    chunks: list[dict[str, Any]],
) -> list[ChunkCitation]:

    citations = []
    seen = set()

    for chunk in chunks:

        citation = build_citation(chunk)

        if citation.chunk_id in seen:
            raise ValueError(
                f"Duplicate chunk ID: {citation.chunk_id}"
            )

        seen.add(citation.chunk_id)

        citations.append(citation)

    return citations
