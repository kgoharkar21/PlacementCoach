from fastapi import APIRouter, Request, Response

from app.database.connection import database_reachable
from app.schemas.health import Health

router = APIRouter(tags=["health"])


@router.get("/health", response_model=Health)
def health(request: Request, response: Response) -> Health:
    """Report API liveness and the outcome of a fresh PostgreSQL query."""
    response.headers["Cache-Control"] = "no-store"
    connected = database_reachable(request.app.state.engine)
    return Health(
        backend="running", database="connected" if connected else "unavailable"
    )
