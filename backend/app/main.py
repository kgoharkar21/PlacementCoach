from asyncio import Semaphore
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from starlette.middleware.base import RequestResponseEndpoint

from app.agents.career import CareerWorkflow
from app.agents.interviews import InterviewWorkflow
from app.agents.jobs import JobWorkflow
from app.agents.learning import LearningWorkflow
from app.agents.tailor import TailorWorkflow
from app.api.routes import (
    applications,
    auth,
    career,
    interviews,
    jobs,
    learning,
    profile,
    rag,
    resumes,
    tailor,
)
from app.api.routes.health import router
from app.core.config import Settings, load_settings
from app.core.errors import configure_errors
from app.database.connection import create_db_engine
from app.rag.ingest import Indexer
from app.rag.local import configured
from app.rag.providers import Providers
from app.services.exports import Store
from app.storage.resumes import LocalFiles


def create_app(
    settings: Settings | None = None, *, providers: Providers | None = None
) -> FastAPI:
    config = settings or load_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.engine = create_db_engine(config)
        app.state.pdf_slots = Semaphore(2)
        async_engine = create_async_engine(
            config.postgres.set(drivername="postgresql+asyncpg"),
            pool_pre_ping=True,
            pool_size=3,
            max_overflow=2,
            pool_timeout=3,
            connect_args={"timeout": 3, "command_timeout": 5},
            hide_parameters=True,
        )
        app.state.sessions = async_sessionmaker(async_engine, expire_on_commit=False)
        app.state.indexer = Indexer(
            config, providers or configured(config), app.state.sessions
        )
        app.state.learning = LearningWorkflow(app.state.indexer)
        app.state.career = CareerWorkflow(app.state.indexer)
        app.state.tailor = TailorWorkflow(
            app.state.indexer, Store(config.resume_storage_dir)
        )
        app.state.interviews = InterviewWorkflow(app.state.indexer)
        app.state.jobs = JobWorkflow(app.state.indexer)
        try:
            yield
        finally:
            app.state.engine.dispose()
            await async_engine.dispose()

    app = FastAPI(title="CareerPilot AI", version="0.1.0", lifespan=lifespan)
    app.state.ttl = config.session_lifetime_seconds
    app.state.settings = config
    app.state.files = LocalFiles(config.resume_storage_dir)
    app.state.origins = [str(origin).rstrip("/") for origin in config.cors_origins]

    @app.middleware("http")
    async def private_cache(
        request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        response = await call_next(request)
        if request.url.path.startswith(
            (
                "/api/v1/auth/",
                "/api/v1/applications",
                "/api/v1/career-chat",
                "/api/v1/agent-runs",
                "/api/v1/profile/",
                "/api/v1/resumes",
                "/api/v1/rag/",
                "/api/v1/interviews",
                "/api/v1/jobs",
                "/api/v1/learning",
                "/api/v1/resume-tailors",
            )
        ):
            response.headers["Cache-Control"] = "private, no-store"
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=app.state.origins,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_credentials=True,
        allow_headers=["X-CareerPilot"],
    )
    configure_errors(app)
    app.include_router(router, prefix="/api/v1")
    app.include_router(applications.router, prefix="/api/v1")
    app.include_router(career.router, prefix="/api/v1")
    app.include_router(auth.router, prefix="/api/v1")
    app.include_router(profile.router, prefix="/api/v1")
    app.include_router(resumes.router, prefix="/api/v1")
    app.include_router(rag.router, prefix="/api/v1")
    app.include_router(interviews.router, prefix="/api/v1")
    app.include_router(jobs.router, prefix="/api/v1")
    app.include_router(learning.router, prefix="/api/v1")
    app.include_router(tailor.router, prefix="/api/v1")
    return app
