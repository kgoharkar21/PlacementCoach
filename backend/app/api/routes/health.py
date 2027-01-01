from tempfile import TemporaryFile

from fastapi import APIRouter, Request, Response
from sqlalchemy.exc import SQLAlchemyError

from app.database.connection import database_reachable
from app.rag.local import WEIGHTS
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


@router.get("/ready")
def ready(request: Request, response: Response) -> dict[str, str]:
    """Cheap repeated probes. Deployed providers must also pass startup inference."""
    response.headers["Cache-Control"] = "no-store"
    state = request.app.state
    settings = state.settings
    checks = {}
    try:
        with state.engine.connect() as conn:
            current = (
                conn.exec_driver_sql(
                    "SELECT version_num FROM alembic_version WHERE EXISTS (SELECT 1 FROM pg_extension WHERE extname='vector')"
                )
                .scalars()
                .all()
            )
            checks["database"] = (
                "ready" if current == ["0009_career"] else "unavailable"
            )
    except SQLAlchemyError:
        checks["database"] = "unavailable"
    try:
        with TemporaryFile(dir=settings.resume_storage_dir) as file:
            file.write(b"ok")
            file.seek(0)
            checks["storage"] = "ready" if file.read() == b"ok" else "unavailable"
    except OSError:
        checks["storage"] = "unavailable"
    for name, provider, files in (
        (
            "embedding",
            settings.rag_embedding_provider,
            ("tokenizer.json", "model.onnx"),
        ),
        ("llm", settings.rag_llm_provider, ("qwen.gguf",)),
    ):
        checks[name] = "disabled"
        if provider == "local":
            try:
                checks[name] = (
                    "ready"
                    if all(
                        (WEIGHTS / f).is_file() and (WEIGHTS / f).stat().st_size
                        for f in files
                    )
                    else "unavailable"
                )
            except OSError:
                checks[name] = "unavailable"
    if "unavailable" in checks.values():
        response.status_code = 503
    return checks
