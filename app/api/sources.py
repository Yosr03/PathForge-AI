from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from app.core.dependencies import RAGServiceDep
from app.schemas.sources import SourceChunkResponse


router = APIRouter(
    prefix="/api/v1/sources",
    tags=["Sources"],
)


@router.get(
    "/{chunk_id}",
    response_model=SourceChunkResponse,
    summary="Retrieve the complete original ESCO chunk",
)
async def get_source(
    chunk_id: UUID,
    rag_service: RAGServiceDep,
):
    result = await rag_service.get_source_chunk(chunk_id)

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Source chunk not found.",
        )

    return SourceChunkResponse.model_validate(result)
