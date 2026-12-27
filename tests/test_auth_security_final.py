from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi import HTTPException, Request, Response
from sqlalchemy.exc import IntegrityError

from app.api import auth, history
from app.core import auth_dependencies
from app.core.auth_migration import migrate_auth_schema
from app.models.user import AuthSession, User
from app.schemas.auth import LoginRequest, RegisterRequest
from app.services import auth_service


def request_with(cookie=False, origin=None):
    headers = []

    if cookie:
        headers.append(
            (
                b"cookie",
                b"pathforge_session=previous-token",
            )
        )

    if origin:
        headers.append((b"origin", origin.encode()))

    return Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/api/v1/auth",
            "headers": headers,
        }
    )


def make_database():
    db = MagicMock()

    db.flush = AsyncMock()
    db.commit = AsyncMock()
    db.rollback = AsyncMock()
    db.scalar = AsyncMock()
    db.execute = AsyncMock()

    def assign_defaults(obj):
        if isinstance(obj, User):
            obj.id = uuid4()
            obj.created_at = datetime.now(UTC)

    db.add.side_effect = assign_defaults

    return db


def make_user():
    return User(
        id=uuid4(),
        first_name="Test",
        last_name="Student",
        email="student@example.com",
        password_hash="stored-hash",
        created_at=datetime.now(UTC),
    )


@pytest.mark.asyncio
async def test_register_login_logout(monkeypatch):
    db = make_database()

    monkeypatch.setattr(
        auth,
        "hash_password",
        AsyncMock(return_value="stored-hash"),
    )

    payload = RegisterRequest(
        first_name="Test",
        last_name="Student",
        email="STUDENT@example.com",
        password="test-password",
    )

    response = Response()

    registered = await auth.register(
        payload,
        request_with(),
        response,
        db,
    )

    assert registered.user.email == "student@example.com"
    assert response.headers["Cache-Control"] == "no-store"

    user = db.add.call_args.args[0]

    assert user.password_hash != payload.password
    db.commit.assert_awaited()

    db.scalar.return_value = user

    monkeypatch.setattr(
        auth,
        "verify_password",
        AsyncMock(return_value=True),
    )

    login_response = Response()

    logged_in = await auth.login(
        LoginRequest(
            email=user.email,
            password="test-password",
        ),
        request_with(cookie=True),
        login_response,
        db,
    )

    assert logged_in.user.id == user.id

    session = db.add.call_args.args[0]

    assert isinstance(session, AuthSession)
    assert session.user_id == user.id
    assert len(session.token_hash) == 64

    cookie = login_response.headers["set-cookie"]

    assert "HttpOnly" in cookie
    assert "samesite=lax" in cookie.lower()
    assert session.token_hash not in cookie

    me_response = Response()

    identity = await auth.me(me_response, user)

    assert identity.id == user.id
    assert me_response.headers["Cache-Control"] == "no-store"

    logout_response = Response()

    logged_out = await auth.logout(
        request_with(cookie=True),
        logout_response,
        db,
    )

    assert logged_out.success is True
    assert "Max-Age=0" in logout_response.headers["set-cookie"]
    assert db.execute.await_count >= 2


@pytest.mark.asyncio
async def test_duplicate_registration(monkeypatch):
    db = make_database()

    monkeypatch.setattr(
        auth,
        "hash_password",
        AsyncMock(return_value="stored-hash"),
    )

    db.flush.side_effect = IntegrityError(
        "INSERT",
        {},
        RuntimeError("Duplicate email"),
    )

    with pytest.raises(HTTPException) as error:
        await auth.register(
            RegisterRequest(
                first_name="Test",
                last_name="Student",
                email="student@example.com",
                password="test-password",
            ),
            request_with(),
            Response(),
            db,
        )

    assert error.value.status_code == 409

    db.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_invalid_login(monkeypatch):
    db = make_database()
    db.scalar.return_value = make_user()

    monkeypatch.setattr(
        auth,
        "verify_password",
        AsyncMock(return_value=False),
    )

    with pytest.raises(HTTPException) as error:
        await auth.login(
            LoginRequest(
                email="student@example.com",
                password="wrong-password",
            ),
            request_with(),
            Response(),
            db,
        )

    assert error.value.status_code == 401
    db.commit.assert_not_awaited()


def test_reject_untrusted_origin():
    with pytest.raises(HTTPException) as error:
        auth.check_origin(request_with(origin="https://untrusted.example"))

    assert error.value.status_code == 403


@pytest.mark.asyncio
async def test_guest_and_expired_session(monkeypatch):
    assert await auth_dependencies.get_optional_user(request_with()) is None

    db = make_database()

    context = MagicMock()
    context.__aenter__ = AsyncMock(return_value=db)
    context.__aexit__ = AsyncMock(return_value=False)

    monkeypatch.setattr(
        auth_dependencies,
        "AsyncSessionLocal",
        lambda: context,
    )

    db.scalar.return_value = None

    with pytest.raises(HTTPException) as error:
        await auth_dependencies.get_optional_user(request_with(cookie=True))

    assert error.value.status_code == 401

    user = make_user()
    db.scalar.return_value = user

    identity = await auth_dependencies.get_optional_user(request_with(cookie=True))

    assert identity is user

    assert await auth_dependencies.get_current_user(user) is user

    with pytest.raises(HTTPException) as error:
        await auth_dependencies.get_current_user(None)

    assert error.value.status_code == 401


@pytest.mark.asyncio
async def test_history_filters_by_authenticated_user():
    db = make_database()
    user = make_user()
    session_id = uuid4()

    db.scalar.return_value = 0

    result = MagicMock()
    result.scalars.return_value.all.return_value = []

    db.execute.return_value = result

    response = await history.get_history(
        db,
        user,
        session_id=session_id,
        limit=10,
        offset=0,
    )

    assert response.total == 0
    assert response.items == []

    query = db.execute.call_args.args[0]
    parameters = query.compile().params

    assert user.id in parameters.values()
    assert session_id in parameters.values()


@pytest.mark.asyncio
async def test_auth_migration_is_idempotent():
    connection = MagicMock()
    connection.execute = AsyncMock()

    await migrate_auth_schema(connection)

    statements = [str(call.args[0]) for call in connection.execute.await_args_list]

    assert len(statements) == 2
    assert "ADD COLUMN IF NOT EXISTS" in statements[0]
    assert "CREATE INDEX IF NOT EXISTS" in statements[1]


def test_token_hashing():
    digest = auth_service.hash_token("test-token")

    assert len(digest) == 64
    assert digest != "test-token"
    assert digest == auth_service.hash_token("test-token")
    assert digest != auth_service.hash_token("different-token")
