from datetime import datetime, timezone
from typing import Any, Literal
from uuid import UUID, uuid4

from app.core.retrieval_filters import validate_filters

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


class ChunkCitation(BaseModel):
    """Metadata of a retrieved source chunk."""

    model_config = ConfigDict(
        frozen=True,
        allow_inf_nan=False,
    )

    chunk_id: str = Field(
        ...,
        description="Unique chunk identifier in Qdrant",
    )

    document_id: str = Field(
        ...,
        description="ESCO occupation URI",
    )

    score: float = Field(
        ...,
        ge=0.0, le=1.0, description="RRF relevance score",
    )

    content_snippet: str = Field(
        ...,
        max_length=500,
    )

    metadata: dict[str, Any] = Field(
        default_factory=dict,
    )


class QueryRequest(BaseModel):
    """Validated PathForge AI chat request."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    session_id: UUID = Field(
        default_factory=uuid4,
        description="Conversation session UUID",
    )

    prompt: str = Field(
        ...,
        min_length=3,
        max_length=2000,
        examples=[
            "Which career suits my Python and SQL skills?"
        ],
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=20,
    )

    filters: dict[str, Any] | None = Field(
        default=None,
        description="Optional metadata filters",
    )

    @field_validator("filters", mode="before")
    @classmethod
    def validate_metadata_filters(cls, value: Any) -> Any:

        if value is None:
            return None

        return validate_filters(value)

    @field_validator("prompt", mode="before")
    @classmethod
    def validate_non_empty(cls, value: Any) -> Any:
        if isinstance(value, str) and not value.strip():
            raise ValueError("Prompt cannot be empty.")
        return value


class StreamEventDTO(BaseModel):
    """Standardized SSE event."""

    event: Literal[
        "status",
        "token",
        "sources",
        "done",
        "error",
    ]

    data: dict[str, Any]


class QueryResponse(BaseModel):
    """Complete synchronous chat response."""

    session_id: UUID
    query: str
    response: str

    citations: list[ChunkCitation] = Field(
        default_factory=list,
    )

    latency_ms: float = Field(
        ...,
        ge=0,
        allow_inf_nan=False,
    )

    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )


class HealthCheckResponse(BaseModel):
    """Backend and dependency health status."""

    status: Literal["healthy", "degraded"]

    version: str = "1.0.0"

    services: dict[str, bool]

    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )



class HistoryItem(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    session_id: UUID
    prompt: str
    response: str
    cited_chunk_ids: list[str]
    latency_ms: float
    ttft_ms: float | None
    created_at: datetime


class HistoryResponse(BaseModel):

    items: list[HistoryItem]
    total: int
    limit: int
    offset: int
