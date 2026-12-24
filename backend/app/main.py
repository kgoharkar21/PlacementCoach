from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.health import router
from app.core.config import Settings, load_settings
from app.core.errors import configure_errors
from app.database.connection import create_db_engine


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or load_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.engine = create_db_engine(config)
        try:
            yield
        finally:
            app.state.engine.dispose()

    app = FastAPI(title="CareerPilot AI", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(origin).rstrip("/") for origin in config.cors_origins],
        allow_methods=["GET"],
    )
    configure_errors(app)
    app.include_router(router, prefix="/api/v1")
    return app
