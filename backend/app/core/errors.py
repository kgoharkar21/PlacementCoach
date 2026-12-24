from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.schemas.health import ApiError


def configure_errors(app: FastAPI) -> None:
    def error(status: int, code: str, message: str) -> JSONResponse:
        payload = ApiError(code=code, message=message)
        return JSONResponse(status_code=status, content=payload.model_dump())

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
