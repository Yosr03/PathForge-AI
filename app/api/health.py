import asyncio
import logging

import httpx
from fastapi import APIRouter, Request, Response
from sqlalchemy import text

from app.core.database import engine
from app.core.settings import settings
from app.schemas.chat import HealthCheckResponse
from app.services.llm_service import MODEL_NAME
from app.services.rag_engine import COLLECTION

router = APIRouter(tags=["Health"])

logger = logging.getLogger("pathforge.health")


async def check_postgres():

    async with engine.connect() as connection:
        result = await connection.execute(text("SELECT 1"))

        return result.scalar_one() == 1


async def check_qdrant():

    async with httpx.AsyncClient(timeout=3.0) as client:
        response = await client.get(f"{settings.qdrant_url}/collections/{COLLECTION}")

        response.raise_for_status()

        collection = response.json()["result"]

        return collection["status"] == "green" and collection.get("points_count", 0) > 0


async def check_ollama():

    async with httpx.AsyncClient(timeout=3.0) as client:
        response = await client.get(f"{settings.ollama_base_url}/api/tags")

        response.raise_for_status()

        models = response.json().get("models", [])

        return any(model.get("name") == MODEL_NAME for model in models)


async def safe_check(check):

    try:
        return bool(
            await asyncio.wait_for(
                check(),
                timeout=5.0,
            )
        )

    except Exception:  # noqa: BLE001
        logger.warning(
            "Health check failed: %s",
            check.__name__,
        )

        return False


@router.get(
    "/health",
    response_model=HealthCheckResponse,
    responses={503: {"model": HealthCheckResponse}},
)
async def health(request: Request, response: Response):

    postgres, qdrant, ollama = await asyncio.gather(
        safe_check(check_postgres),
        safe_check(check_qdrant),
        safe_check(check_ollama),
    )

    services = {
        "api": True,
        "postgresql": postgres,
        "qdrant": qdrant,
        "ollama": ollama,
        "rag": bool(
            getattr(
                getattr(request.app.state, "rag_service", None),
                "ready",
                False,
            )
        ),
    }

    llm_service = getattr(request.app.state, "llm_service", None)

    if llm_service is not None and getattr(llm_service, "provider", "ollama") == "groq":
        services["groq"] = await safe_check(llm_service.check_provider)

    healthy = all(services.values())

    if not healthy:
        response.status_code = 503

    return HealthCheckResponse(
        status="healthy" if healthy else "degraded",
        services=services,
    )
