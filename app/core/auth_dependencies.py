from typing import Annotated

from fastapi import Depends, HTTPException, Request

from app.core.database import AsyncSessionLocal
from app.models.user import User
from app.services.auth_service import COOKIE_NAME, get_session_user


async def get_optional_user(request: Request) -> User | None:
    token = request.cookies.get(COOKIE_NAME)

    if not token:
        return None

    async with AsyncSessionLocal() as db:
        user = await get_session_user(db, token)

        if user is None:
            raise HTTPException(
                status_code=401,
                detail="Session expired or invalid.",
            )

        return user


async def get_current_user(
    user: Annotated[User | None, Depends(get_optional_user)],
) -> User:
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
        )

    return user


OptionalUserDep = Annotated[
    User | None,
    Depends(get_optional_user),
]

CurrentUserDep = Annotated[
    User,
    Depends(get_current_user),
]
