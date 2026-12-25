from uuid import UUID

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.core.auth_dependencies import CurrentUserDep
from app.core.dependencies import DBSessionDep
from app.models.chat import ChatMessage
from app.schemas.chat import (
    HistoryItem,
    HistoryResponse,
)

router = APIRouter(
    prefix="/api/v1",
    tags=["History"],
)


@router.get(
    "/history",
    response_model=HistoryResponse,
)
async def get_history(
    session: DBSessionDep,
    user: CurrentUserDep,
    session_id: UUID | None = None,
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):

    statement = select(ChatMessage).where(
        ChatMessage.user_id == user.id
    )

    count_statement = select(func.count(ChatMessage.id)).where(
        ChatMessage.user_id == user.id
    )

    if session_id is not None:
        condition = ChatMessage.session_id == session_id

        statement = statement.where(condition)

        count_statement = count_statement.where(condition)

    total = await session.scalar(count_statement)

    statement = (
        statement.order_by(
            ChatMessage.created_at.desc(),
            ChatMessage.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )

    result = await session.execute(statement)

    messages = result.scalars().all()

    return HistoryResponse(
        items=[HistoryItem.model_validate(message) for message in messages],
        total=total or 0,
        limit=limit,
        offset=offset,
    )
