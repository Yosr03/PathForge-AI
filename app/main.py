import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth import router as auth_router
from app.api.chat import router as chat_router
from app.api.health import router as health_router
from app.api.history import router as history_router
from app.api.profile import router as profile_router
from app.api.sources import router as sources_router
from app.core.database import (
    close_database,
    initialize_database,
)
from app.core.exceptions import register_exception_handlers
from app.core.settings import settings
from app.services.llm_async_service import AsyncLLMService
from app.services.rag_async_service import AsyncRAGService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("pathforge")


def create_app(
    rag_service_factory=AsyncRAGService,
    llm_service_factory=AsyncLLMService,
) -> FastAPI:
    """Create the PathForge AI application."""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        """Manage shared application resources."""

        logger.info("Starting PathForge AI Backend...")

        app.state.started = False
        app.state.rag_service = None
        app.state.llm_service = None

        rag_service = None
        llm_service = None

        try:
            await initialize_database()

            rag_service = rag_service_factory()

            await rag_service.initialize()

            llm_service = llm_service_factory()

            app.state.rag_service = rag_service
            app.state.llm_service = llm_service

            app.state.started = True

            logger.info("PathForge AI Backend ready.")

            yield

        finally:
            app.state.started = False

            try:
                if llm_service is not None:
                    await llm_service.close()

            finally:
                try:
                    if rag_service is not None:
                        await rag_service.close()

                finally:
                    try:
                        await close_database()
                    finally:
                        app.state.rag_service = None
                        app.state.llm_service = None

                    logger.info("PathForge AI Backend stopped.")

    application = FastAPI(
        title="PathForge AI API",
        description=(
            "Intelligent career guidance platform powered by "
            "Hybrid RAG, CrossEncoder reranking and SSE streaming."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    @application.get("/", tags=["General"])
    async def root():
        return {
            "application": "PathForge AI",
            "version": "1.0.0",
            "status": "running",
            "documentation": "/docs",
        }

    register_exception_handlers(application)

    application.include_router(auth_router)
    application.include_router(chat_router)
    application.include_router(health_router)
    application.include_router(history_router)
    application.include_router(sources_router)
    application.include_router(profile_router)

    return application


app = create_app()
