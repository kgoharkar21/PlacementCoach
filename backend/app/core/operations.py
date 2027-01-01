"""Single-worker admission control and redacted HTTP events."""

import json
import logging
from collections import OrderedDict
from contextvars import ContextVar
from datetime import UTC, datetime
from hashlib import sha256
from time import monotonic
from uuid import UUID, uuid4

from starlette.datastructures import Headers, MutableHeaders
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.errors import PublicError

LIMIT = 2 * 1024 * 1024
log = logging.getLogger("uvicorn.error.careerpilot")
_request_id: ContextVar[str | None] = ContextVar("request_id", default=None)


def run_event(workflow: str, run_id: UUID, stage: str, code: str | None = None) -> None:
    """Only server-defined labels and IDs, after the transition commits."""
    log.info(
        json.dumps(
            {
                "event": workflow + "_run",
                "timestamp": datetime.now(UTC).isoformat(),
                "request_id": _request_id.get(),
                "run_id": str(run_id),
                "status": stage,
                "error_code": code,
            }
        )
    )


class Admission:
    """Fixed one-minute windows, called only from the app event loop."""

    def __init__(self) -> None:
        self.windows: OrderedDict[bytes, tuple[float, int]] = OrderedDict()

    def check(self, action: str, subject: str, limit: int) -> None:
        key = sha256(f"{action}/{subject}".encode()).digest()
        now = monotonic()
        while self.windows and next(iter(self.windows.values()))[0] <= now:
            self.windows.popitem(last=False)
        ends, count = self.windows.get(key, (now + 60, 0))
        if count >= limit or (not count and len(self.windows) >= 10000):
            raise PublicError(
                429, "rate_limited", "Too many requests. Try again in a minute."
            )
        self.windows[key] = (ends, count + 1)


class RequestEvents:
    def __init__(self, app: ASGIApp, upload_bytes: int):
        self.app = app
        self.upload_limit = upload_bytes + 8192

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        started = monotonic()
        request_id = uuid4().hex
        headers = Headers(scope=scope)
        path = scope["path"]
        upload = (
            scope["method"] == "POST"
            and (
                path in {"/api/v1/jobs/pdf", "/api/v1/resumes"}
                or (path.startswith("/api/v1/resumes/") and path.endswith("/versions"))
            )
            and headers.get("content-type", "")
            .lower()
            .startswith("multipart/form-data;")
        )
        limit = self.upload_limit if upload else LIMIT
        size = 0
        status = 0
        failed = False

        async def limited() -> Message:
            nonlocal size
            message = await receive()
            size += len(message.get("body", b""))
            if size > limit:
                raise HTTPException(413)
            return message

        async def respond(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                outgoing = MutableHeaders(scope=message)
                outgoing["X-Request-ID"] = request_id
                if status == 429 and (
                    path.startswith(("/api/v1/auth/", "/api/v1/rag/"))
                    or upload
                    or path == "/api/v1/learning/materials"
                ):
                    outgoing.setdefault("Retry-After", "60")
                if scope["path"] not in {"/api/v1/health", "/api/v1/ready"}:
                    outgoing["Cache-Control"] = "private, no-store"
            await send(message)

        token = _request_id.set(request_id)
        try:
            length = headers.get("content-length", "0")
            if (
                not length.isascii()
                or not length.isdecimal()
                or len(length) > 10
                or int(length) > limit
            ):
                await JSONResponse(
                    {
                        "code": "file_too_large" if upload else "too_large",
                        "message": "Request is too large.",
                    },
                    413,
                )(scope, receive, respond)
            else:
                await self.app(scope, limited, respond)
        except Exception:  # noqa: BLE001 - prevent server tracebacks containing private inputs
            failed = True
            if not status:
                await JSONResponse(
                    {
                        "code": "internal_error",
                        "message": "An unexpected error occurred.",
                    },
                    500,
                )(scope, receive, respond)
            else:
                # Abort an incomplete stream without leaking the original exception.
                raise RuntimeError("Response interrupted") from None
        finally:
            _request_id.reset(token)
            route = getattr(scope.get("route"), "path", "unmatched")
            method = scope["method"]
            log.info(
                json.dumps(
                    {
                        "event": "http",
                        "timestamp": datetime.now(UTC).isoformat(),
                        "request_id": request_id,
                        "method": method
                        if method
                        in {"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"}
                        else "other",
                        "route": route,
                        "status": status,
                        "failed": failed or status >= 500,
                        "elapsed_ms": round((monotonic() - started) * 1000, 1),
                    }
                )
            )
