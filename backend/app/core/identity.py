"""FastAPI Users integration with opaque cookies and digest-only session storage."""

from collections.abc import AsyncIterator
from datetime import datetime
from hashlib import sha256
from typing import Annotated, Any
from uuid import UUID

from fastapi import Depends, Request, Response
from fastapi_users import BaseUserManager, UUIDIDMixin
from fastapi_users.authentication import CookieTransport
from fastapi_users.authentication.strategy.db import DatabaseStrategy
from fastapi_users_db_sqlalchemy import SQLAlchemyUserDatabase
from fastapi_users_db_sqlalchemy.access_token import SQLAlchemyAccessTokenDatabase
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import load_only

from app.core.errors import PublicError
from app.models import AccessToken, StudentProfile, User

COOKIE = "__Host-careerpilot"


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    async with request.app.state.sessions() as session:
        yield session


Session = Annotated[AsyncSession, Depends(get_session)]


class UserStore(SQLAlchemyUserDatabase[User, UUID]):
    async def get(self, id: UUID) -> User | None:
        # Protected requests never need the password hash.
        return await self.session.get(
            User, id, options=[load_only(User.email, User.is_active)]
        )

    async def get_by_email(self, email: str) -> User | None:
        # Canonical lowercase storage lets PostgreSQL use the unique email index.
        return await self.session.scalar(
            select(User).where(User.email == email.lower())
        )

    async def create(self, create_dict: dict[str, Any]) -> User:
        # One transaction for both records, including concurrent duplicate signups.
        name = create_dict.pop("full_name")
        user = User(**create_dict)
        self.session.add(user)
        await self.session.flush()
        self.session.add(StudentProfile(user_id=user.id, full_name=name))
        await self.session.commit()
        return user


class StudentManager(UUIDIDMixin, BaseUserManager[User, UUID]):
    pass


def manager(session: AsyncSession) -> StudentManager:
    return StudentManager(UserStore(session, User))


def token_digest(token: str) -> str:
    # Only random, provider-generated session identifiers pass through this function.
    return sha256(token.encode()).hexdigest()


class SessionStore(SQLAlchemyAccessTokenDatabase[AccessToken]):
    created_at: datetime | None = None

    async def create(self, create_dict: dict[str, Any]) -> AccessToken:
        generated = AccessToken(**create_dict)
        self.session.add(
            AccessToken(token=token_digest(generated.token), user_id=generated.user_id)
        )
        await self.session.commit()
        return generated

    async def get_by_token(
        self, token: str, max_age: datetime | None = None
    ) -> AccessToken | None:
        record = await super().get_by_token(token_digest(token), max_age)
        self.created_at = record.created_at if record else None
        return record


def strategy(request: Request, session: AsyncSession) -> DatabaseStrategy:
    return DatabaseStrategy(
        SessionStore(session, AccessToken), lifetime_seconds=request.app.state.ttl
    )


def transport(request: Request) -> CookieTransport:
    return CookieTransport(
        cookie_name=COOKIE,
        cookie_max_age=request.app.state.ttl,
        cookie_secure=True,
        cookie_httponly=True,
        cookie_samesite="lax",
    )


async def current_user(request: Request, response: Response, session: Session) -> User:
    token = request.cookies.get(COOKIE)
    tokens = strategy(request, session)
    user = await tokens.read_token(token, manager(session))
    issued = tokens.database.created_at
    if not user or not user.is_active or not issued:
        raise PublicError(401, "session_required", "Please sign in again.")
    response.headers["X-Session-Expires"] = str(
        int((issued.timestamp() + request.app.state.ttl) * 1000)
    )
    return user


Student = Annotated[User, Depends(current_user)]


def check_origin(request: Request) -> None:
    if request.method in {"POST", "PUT", "PATCH", "DELETE"} and (
        request.headers.get("origin") not in request.app.state.origins
        or request.headers.get("x-careerpilot") != "1"
    ):
        raise PublicError(
            403, "invalid_origin", "Request origin could not be verified."
        )
