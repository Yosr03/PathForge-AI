from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chat import (
    AuditLog,
    ChatMessage,
    CitedChunk,
)
from app.services.llm_service import context_excerpt


async def save_conversation(
    session: AsyncSession,
    query,
    response,
    documents,
    retrieval_ms,
    latency_ms,
    ttft_ms,
    generation,
    user_id: UUID,
):

    if user_id is None:
        raise ValueError("Conversation owner is required.")

    message_id = uuid4()

    message = ChatMessage(
        id=message_id,
        session_id=query.session_id,
        user_id=user_id,
        prompt=query.prompt,
        response=response,
        cited_chunk_ids=[str(doc["point_id"]) for doc in documents],
        latency_ms=latency_ms,
        ttft_ms=ttft_ms,
    )

    async with session.begin():
        session.add(message)

        await session.flush()

        for rank, doc in enumerate(documents, start=1):
            session.add(
                CitedChunk(
                    message_id=message_id,
                    chunk_id=UUID(str(doc["point_id"])),
                    document_id=doc["uri"],
                    title=doc["title"],
                    content=context_excerpt(doc["text"]),
                    source=doc["source"],
                    chunk_index=doc["chunk_index"],
                    rank=rank,
                    cosine_score=doc["cosine_score"],
                    rrf_score=doc["rrf_score"],
                    rerank_score=doc["rerank_score"],
                )
            )

        session.add(
            AuditLog(
                message_id=message_id,
                model_name=generation["model"],
                prompt_tokens=generation.get("prompt_eval_count"),
                completion_tokens=generation.get("eval_count"),
                retrieval_ms=retrieval_ms,
                generation_ms=generation["generation_ms"],
                llm_ttft_ms=generation.get("ttft_ms"),
                estimated_cost_usd=None,
                done_reason=generation.get("done_reason"),
            )
        )

    return message_id
