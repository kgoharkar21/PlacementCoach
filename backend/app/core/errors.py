from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException

from app.schemas.health import ApiError


class PublicError(Exception):
    """A controlled error safe to display without including request input."""

    def __init__(self, status: int, code: str, message: str):
        self.status = status
        self.code = code
        self.message = message


def configure_errors(app: FastAPI) -> None:
    def error(status: int, code: str, message: str) -> JSONResponse:
        payload = ApiError(code=code, message=message)
        return JSONResponse(status_code=status, content=payload.model_dump())

    @app.exception_handler(PublicError)
    async def public_error(request: Request, exc: PublicError) -> JSONResponse:
        return error(exc.status, exc.code, exc.message)

    @app.exception_handler(SQLAlchemyError)
    @app.exception_handler(OSError)
    async def unavailable(request: Request, exc: Exception) -> JSONResponse:
        return error(
            503, "service_unavailable", "Service unavailable. Please try again."
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return error(422, "invalid_request", "Check the request parameters.")

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
        response = error(exc.status_code, "http_error", "Request could not be served.")
        if exc.headers:
            response.headers.update(exc.headers)
        return response

    @app.exception_handler(Exception)
    async def server_error(request: Request, exc: Exception) -> JSONResponse:
        return error(500, "internal_error", "An unexpected error occurred.")
