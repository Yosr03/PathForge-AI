import os

from fastapi import APIRouter, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.auth_dependencies import CurrentUserDep
from app.core.dependencies import DBSessionDep
from app.core.settings import settings
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    LogoutResponse,
    RegisterRequest,
    UserResponse,
)
from app.services.auth_service import (
    COOKIE_NAME,
    SESSION_DURATION,
    create_session,
    hash_password,
    revoke_session,
    verify_password,
)


router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Authentication"],
)

COOKIE_SECURE = (
    os.getenv("AUTH_COOKIE_SECURE", "false").lower() == "true"
)


def check_origin(request: Request) -> None:
    origin = request.headers.get("origin")

    if origin is not None and origin not in settings.cors_origins:
        raise HTTPException(
            status_code=403,
            detail="Origin not allowed.",
        )


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=int(SESSION_DURATION.total_seconds()),
        path="/",
    )

    response.headers["Cache-Control"] = "no-store"


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=201,
)
async def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: DBSessionDep,
):
    check_origin(request)

    password_hash = await hash_password(payload.password)

    user = User(
        last_name=payload.last_name,
        first_name=payload.first_name,
        email=payload.email,
        password_hash=password_hash,
    )

    try:
        db.add(user)
        await db.flush()

        await db.commit()

    except IntegrityError:
        await db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Email already registered.",
        )

    response.headers["Cache-Control"] = "no-store"

    return AuthResponse(
        user=UserResponse.model_validate(user)
    )


@router.post(
    "/login",
    response_model=AuthResponse,
)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: DBSessionDep,
):
    check_origin(request)

    user = await db.scalar(
        select(User).where(
            User.email == payload.email
        )
    )

    if user is None or not await verify_password(
        payload.password,
        user.password_hash,
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
        )

    old_token = request.cookies.get(COOKIE_NAME)

    if old_token:
        await revoke_session(db, old_token)

    token = await create_session(db, user.id)

    await db.commit()

    set_session_cookie(response, token)

    return AuthResponse(
        user=UserResponse.model_validate(user)
    )


@router.get(
    "/me",
    response_model=UserResponse,
)
async def me(
    response: Response,
    user: CurrentUserDep,
):
    response.headers["Cache-Control"] = "no-store"

    return UserResponse.model_validate(user)


@router.post(
    "/logout",
    response_model=LogoutResponse,
)
async def logout(
    request: Request,
    response: Response,
    db: DBSessionDep,
):
    check_origin(request)

    token = request.cookies.get(COOKIE_NAME)

    if token:
        await revoke_session(db, token)
        await db.commit()

    response.delete_cookie(
        key=COOKIE_NAME,
        path="/",
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
    )

    response.headers["Cache-Control"] = "no-store"

    return LogoutResponse(success=True)
