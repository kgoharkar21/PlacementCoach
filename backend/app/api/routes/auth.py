from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Request, Response
from fastapi.security import OAuth2PasswordRequestForm
from fastapi_users import exceptions, schemas
from sqlalchemy.exc import IntegrityError

from app.core.errors import PublicError
from app.core.identity import (
    COOKIE,
    Session,
    Student,
    check_origin,
    manager,
    strategy,
    transport,
)
from app.schemas.student import Credentials, Registration

router = APIRouter(
    prefix="/auth",
    tags=["student authentication"],
    dependencies=[Depends(check_origin)],
)


class ProviderRegistration(schemas.BaseUserCreate):
    full_name: str


@router.post("/register", status_code=201)
async def register(
    data: Registration, request: Request, session: Session
) -> dict[str, str]:
    request.app.state.admission.check("register", data.email.lower(), 5)
    payload = ProviderRegistration(**data.model_dump(exclude={"confirm_password"}))
    try:
        await manager(session).create(payload, safe=True)
    except (exceptions.UserAlreadyExists, IntegrityError):
        await session.rollback()
        raise PublicError(
            409,
            "registration_conflict",
            "Unable to create this account. If you already registered, sign in.",
        ) from None
    return {"message": "Account created. Sign in to continue."}


@router.post("/login", status_code=204)
async def login(data: Credentials, request: Request, session: Session) -> Response:
    request.app.state.admission.check("login", data.email.lower(), 10)
    credentials = OAuth2PasswordRequestForm(username=data.email, password=data.password)
    user = await manager(session).authenticate(credentials)
    if not user or not user.is_active:
        raise PublicError(401, "invalid_credentials", "Email or password is incorrect.")
    first_login = user.last_login is None
    user.last_login = datetime.now(UTC)
    tokens = strategy(request, session)
    previous = request.cookies.get(COOKIE)
    if previous:
        await tokens.destroy_token(previous, user)
    token = await tokens.write_token(user)
    response = await transport(request).get_login_response(token)
    if first_login:
        response.headers["X-First-Login"] = "1"
    return response


@router.post("/logout", status_code=204)
async def logout(request: Request, session: Session, user: Student) -> Response:
    await strategy(request, session).destroy_token(request.cookies[COOKIE], user)
    return await transport(request).get_logout_response()
