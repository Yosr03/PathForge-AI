import asyncio
import json
import logging
import time
from uuid import UUID, uuid4

import anyio
from fastapi import APIRouter, HTTPException
from sse_starlette.sse import EventSourceResponse

from app.core.auth_dependencies import OptionalUserDep
from app.core.database import AsyncSessionLocal
from app.core.dependencies import (
    LLMServiceDep,
    RAGServiceDep,
)
from app.schemas.chat import (
    QueryRequest,
    QueryResponse,
    StreamEventDTO,
)
from app.services.chat_repository import save_conversation
from app.services.citation_builder import build_citations
from app.services.context_manager import select_context
from app.services.llm_async_service import prepare_retrieval_query

logger = logging.getLogger("pathforge.chat")

router = APIRouter(
    prefix="/api/v1/chat",
    tags=["Chat"],
)


def sse_event(event, **data):

    dto = StreamEventDTO(
        event=event,
        data={
            "type": event,
            **data,
        },
    )

    return {
        "event": dto.event,
        "data": json.dumps(
            dto.data,
            ensure_ascii=False,
        ),
    }


async def event_generator(
    query,
    rag_service,
    llm_service,
    user_id: UUID | None = None,
):

    start = time.perf_counter()
    session_id = str(query.session_id)
    first_token_ms = None
    response_parts = []

    try:
        yield sse_event(
            "status",
            session_id=session_id,
            message="Searching relevant ESCO documents...",
        )

        (
            retrieval_prompt,
            translation_ms,
            translation_state,
        ) = await prepare_retrieval_query(
            query.prompt,
            llm_service,
        )
        retrieval = await rag_service.search_chunks(
            retrieval_prompt,
            top_k=query.top_k,
            filters=query.filters,
        )

        documents = select_context(
            query.prompt,
            retrieval["results"],
        )

        citations = [
            citation.model_dump(mode="json") for citation in build_citations(documents)
        ]

        yield sse_event(
            "sources",
            session_id=session_id,
            chunks=citations,
            retrieval_ms=retrieval["total_ms"],
            translation_ms=translation_ms,
            query_translation=translation_state,
        )

        if not documents:
            yield sse_event(
                "error",
                session_id=session_id,
                code="NO_RELEVANT_DOCUMENTS",
                message="Aucun document ESCO pertinent trouvé.",
            )

            return

        yield sse_event(
            "status",
            session_id=session_id,
            message="Generating your career guidance...",
        )

        stream = llm_service.stream(
            query.prompt,
            documents,
        )

        generation = None

        try:
            async for item in stream:
                event = item["event"]
                data = item["data"]

                if event == "token":
                    response_parts.append(data["text"])

                    if first_token_ms is None:
                        first_token_ms = round(
                            (time.perf_counter() - start) * 1000,
                            2,
                        )

                    yield sse_event(
                        "token",
                        session_id=session_id,
                        content=data["text"],
                        text=data["text"],
                    )

                elif event == "done":
                    generation = data

        finally:
            with anyio.CancelScope(shield=True):
                await stream.aclose()

        if generation is None:
            raise RuntimeError("Incomplete LLM stream.")

        total_ms = round(
            (time.perf_counter() - start) * 1000,
            2,
        )

        processing_ms = total_ms

        message_id = uuid4()
        persistence_ms = 0.0
        persisted = False

        if user_id is not None:
            persistence_start = time.perf_counter()

            async with AsyncSessionLocal() as session:
                message_id = await save_conversation(
                    session=session,
                    query=query,
                    response="".join(response_parts),
                    documents=documents,
                    retrieval_ms=retrieval["total_ms"],
                    latency_ms=total_ms,
                    ttft_ms=first_token_ms,
                    generation=generation,
                    user_id=user_id,
                )

            persistence_ms = round(
                (time.perf_counter() - persistence_start) * 1000,
                2,
            )
            persisted = True

        total_ms = round(
            (time.perf_counter() - start) * 1000,
            2,
        )

        yield sse_event(
            "done",
            session_id=session_id,
            message_id=str(message_id),
            persisted=persisted,
            persistence_ms=persistence_ms,
            latency_ms=processing_ms,
            total_latency_ms=total_ms,
            sources=citations,
            ttft_ms=first_token_ms,
            retrieval_ms=retrieval["total_ms"],
            translation_ms=translation_ms,
            query_translation=translation_state,
            llm_ttft_ms=generation.get("ttft_ms"),
            generation_ms=generation.get("generation_ms"),
            prompt_bytes=generation.get("prompt_bytes"),
            ollama_timings_ms=generation.get("ollama_timings_ms"),
            model=generation.get("model"),
            prompt_eval_count=generation.get("prompt_eval_count"),
            eval_count=generation.get("eval_count"),
            done_reason=generation.get("done_reason"),
            **(
                {
                    "llm_provider": "groq",
                    "groq_timings_ms": generation.get("groq_timings_ms"),
                }
                if generation.get("provider") == "groq"
                else {}
            ),
        )

    except asyncio.CancelledError:
        logger.info("Client disconnected: %s", session_id)
        raise

    except Exception:
        logger.exception("Chat streaming failed.")

        yield sse_event(
            "error",
            session_id=session_id,
            code="CHAT_STREAM_ERROR",
            message="Impossible de terminer la réponse. Réessayez.",
        )


@router.post(
    "/stream",
    summary="Stream career guidance using Hybrid RAG",
    response_class=EventSourceResponse,
)
async def stream_chat(
    query: QueryRequest,
    rag_service: RAGServiceDep,
    llm_service: LLMServiceDep,
    user: OptionalUserDep,
):

    return EventSourceResponse(
        event_generator(
            query,
            rag_service,
            llm_service,
            user_id=user.id if user else None,
        ),
        ping=15,
        send_timeout=30,
    )


@router.post("/sync", response_model=QueryResponse)
async def sync_chat(
    query: QueryRequest,
    rag_service: RAGServiceDep,
    llm_service: LLMServiceDep,
    user: OptionalUserDep,
):

    start = time.perf_counter()

    retrieval_prompt, _, _ = await prepare_retrieval_query(
        query.prompt,
        llm_service,
    )
    retrieval = await rag_service.search_chunks(
        retrieval_prompt,
        top_k=query.top_k,
        filters=query.filters,
    )

    documents = select_context(
        query.prompt,
        retrieval["results"],
    )

    if not documents:
        raise HTTPException(
            status_code=404,
            detail="No relevant ESCO documents found.",
        )

    response_parts = []
    first_token_ms = None
    generation = None

    stream = llm_service.stream(
        query.prompt,
        documents,
    )

    try:
        async for item in stream:
            if item["event"] == "token":
                if first_token_ms is None:
                    first_token_ms = round(
                        (time.perf_counter() - start) * 1000,
                        2,
                    )

                response_parts.append(item["data"]["text"])

            elif item["event"] == "done":
                generation = item["data"]

    finally:
        with anyio.CancelScope(shield=True):
            await stream.aclose()

    if generation is None or not response_parts:
        raise HTTPException(
            status_code=503,
            detail="Incomplete LLM response.",
        )

    response_text = "".join(response_parts)

    processing_ms = round(
        (time.perf_counter() - start) * 1000,
        2,
    )

    if user is not None:
        async with AsyncSessionLocal() as session:
            await save_conversation(
                session=session,
                query=query,
                response=response_text,
                documents=documents,
                retrieval_ms=retrieval["total_ms"],
                latency_ms=processing_ms,
                ttft_ms=first_token_ms,
                generation=generation,
                user_id=user.id,
            )

    return QueryResponse(
        session_id=query.session_id,
        query=query.prompt,
        response=response_text,
        citations=build_citations(documents),
        latency_ms=processing_ms,
    )
