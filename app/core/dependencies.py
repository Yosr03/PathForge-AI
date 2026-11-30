from typing import Annotated

from fastapi import Depends, HTTPException, Request, status

from app.services.rag_async_service import AsyncRAGService
from app.services.llm_async_service import AsyncLLMService


def get_rag_service(request: Request) -> AsyncRAGService:
    """Return the shared RAG service."""

    service = getattr(
        request.app.state,
        "rag_service",
        None,
    )

    if service is None or not service.ready:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="RAG service is not available.",
        )

    return service


def get_llm_service(request: Request) -> AsyncLLMService:
    """Return the shared LLM client."""

    service = getattr(
        request.app.state,
        "llm_service",
        None,
    )

    if service is None or not service.ready:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="LLM service is not available.",
        )

    return service


RAGServiceDep = Annotated[
    AsyncRAGService,
    Depends(get_rag_service),
]


LLMServiceDep = Annotated[
    AsyncLLMService,
    Depends(get_llm_service),
]



from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db_session


DBSessionDep = Annotated[
    AsyncSession,
    Depends(get_db_session),
]
