import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.models.user import AuthSession, User


password_hasher = PasswordHasher()

SESSION_DURATION = timedelta(days=7)
COOKIE_NAME = "pathforge_session"


async def hash_password(password: str) -> str:
    return await run_in_threadpool(
        password_hasher.hash,
        password,
    )


async def verify_password(
    password: str,
    password_hash: str,
) -> bool:
    try:
        return await run_in_threadpool(
            password_hasher.verify,
            password_hash,
            password,
        )
    except (VerificationError, InvalidHashError):
        return False


def hash_token(token: str) -> str:
    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


async def create_session(
    db: AsyncSession,
    user_id: UUID,
) -> str:
    token = secrets.token_urlsafe(32)

    session = AuthSession(
        user_id=user_id,
        token_hash=hash_token(token),
        expires_at=datetime.now(UTC) + SESSION_DURATION,
    )

    db.add(session)

    await db.flush()

    return token


async def get_session_user(
    db: AsyncSession,
    token: str,
) -> User | None:
    statement = (
        select(User)
        .join(
            AuthSession,
            AuthSession.user_id == User.id,
        )
        .where(
            AuthSession.token_hash == hash_token(token),
            AuthSession.expires_at > datetime.now(UTC),
        )
    )

    return await db.scalar(statement)


async def revoke_session(
    db: AsyncSession,
    token: str,
) -> None:
    await db.execute(
        delete(AuthSession).where(
            AuthSession.token_hash == hash_token(token)
        )
    )
