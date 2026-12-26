import asyncio
import json
import logging
import time
from collections.abc import AsyncGenerator
from typing import Any

import httpx

from app.services.llm_service import (
    MODEL_NAME,
    OLLAMA_URL,
    LLMService,
)

logger = logging.getLogger("pathforge.llm")


def duration_ms(value: Any) -> float | None:
    if isinstance(value, int) and value >= 0:
        return round(value / 1_000_000, 2)
    return None


class AsyncLLMService:
    """Asynchronous Ollama client with real streaming."""

    def __init__(self):
        self.model_name = MODEL_NAME
        self.prompt_builder = LLMService()

        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(
                240.0,
                connect=10.0,
            )
        )

        self._closed = False
        self._close_task: asyncio.Task | None = None

    @property
    def ready(self) -> bool:
        return not self._closed

    def build_payload(
        self,
        query: str,
        documents: list[dict[str, Any]],
        stream: bool,
    ) -> dict[str, Any]:

        if not isinstance(query, str) or not query.strip():
            raise ValueError("The query cannot be empty.")

        if not documents:
            raise ValueError("No ESCO documents were provided.")

        return {
            "model": self.model_name,
            "prompt": self.prompt_builder.build_prompt(
                query,
                documents,
            ),
            "stream": stream,
            "options": {
                "temperature": 0,
                "num_predict": 180,
                "num_ctx": 4096,
            },
        }

    async def stream(
        self,
        query: str,
        documents: list[dict[str, Any]],
    ) -> AsyncGenerator[dict[str, Any], None]:
        """Stream real response fragments from Ollama."""

        if not self.ready:
            raise RuntimeError("LLM service is closed.")

        payload = self.build_payload(
            query,
            documents,
            stream=True,
        )

        start = time.perf_counter()
        first_token_ms = None
        completed = False

        async with self._client.stream(
            "POST",
            OLLAMA_URL,
            json=payload,
        ) as response:
            response.raise_for_status()

            async for line in response.aiter_lines():
                if not line.strip():
                    continue

                chunk = json.loads(line)

                if chunk.get("error"):
                    raise RuntimeError(chunk["error"])

                fragment = chunk.get("response", "")

                if fragment:
                    if first_token_ms is None:
                        first_token_ms = (time.perf_counter() - start) * 1000

                    yield {
                        "event": "token",
                        "data": {
                            "text": fragment,
                        },
                    }

                if chunk.get("done") is True:
                    completed = True

                    generation_ms = (time.perf_counter() - start) * 1000

                    yield {
                        "event": "done",
                        "data": {
                            "model": chunk.get(
                                "model",
                                self.model_name,
                            ),
                            "ttft_ms": (
                                round(first_token_ms, 2)
                                if first_token_ms is not None
                                else None
                            ),
                            "generation_ms": round(generation_ms, 2),
                            "prompt_bytes": len(payload["prompt"].encode("utf-8")),
                            "ollama_timings_ms": {
                                "load": duration_ms(chunk.get("load_duration")),
                                "prompt_eval": duration_ms(
                                    chunk.get("prompt_eval_duration")
                                ),
                                "eval": duration_ms(chunk.get("eval_duration")),
                                "total": duration_ms(chunk.get("total_duration")),
                            },
                            "prompt_eval_count": chunk.get("prompt_eval_count"),
                            "eval_count": chunk.get("eval_count"),
                            "done_reason": chunk.get("done_reason"),
                        },
                    }

                    break

        if not completed:
            raise RuntimeError("Ollama stream ended before completion.")

    async def _close_client(self) -> None:
        await self._client.aclose()
        logger.info("Async LLM service closed.")

    async def close(self) -> None:
        """Protect HTTP cleanup from caller cancellation."""

        if self._close_task is None:
            self._closed = True

            self._close_task = asyncio.create_task(self._close_client())

        await asyncio.shield(self._close_task)
