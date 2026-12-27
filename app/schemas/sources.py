from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SourceMetadata(BaseModel):
    model_config = ConfigDict(frozen=True)

    title: str = Field(min_length=1)
    source: str = Field(min_length=1)
    source_version: str | None = None
    type: Literal["occupation"]
    chunk_index: int = Field(ge=0)


class SourceChunkResponse(BaseModel):
    """Complete original ESCO chunk retrieved from Qdrant."""

    model_config = ConfigDict(frozen=True)

    chunk_id: UUID
    document_id: str = Field(min_length=1)
    content: str = Field(min_length=1)
    metadata: SourceMetadata
