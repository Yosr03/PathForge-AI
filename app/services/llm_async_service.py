import asyncio
import json
import logging
import os
import re
import time
from collections.abc import AsyncGenerator
from contextlib import aclosing
from typing import Any

import httpx

from app.services.groq_service import (
    GROQ_DEFAULT_MODEL,
    GROQ_MODELS,
    GroqLLMClient,
)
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
    """Asynchronous local or external LLM client."""

    def __init__(
        self,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        provider: str | None = None,
        api_key: str | None = None,
    ):
        self.provider = (
            (provider or os.getenv("LLM_PROVIDER", "ollama")).strip().lower()
        )

        if self.provider not in {"ollama", "groq"}:
            raise ValueError("Unsupported LLM provider.")

        key = (
            api_key if api_key is not None else os.getenv("GROQ_API_KEY", "")
        ).strip()

        self.model_name = MODEL_NAME

        if self.provider == "groq":
            if not key:
                raise ValueError("Groq provider requires an API key.")

            self.model_name = os.getenv("GROQ_MODEL", GROQ_DEFAULT_MODEL).strip()

            if self.model_name not in GROQ_MODELS:
                raise ValueError("Unsupported Groq model.")
        self.prompt_builder = LLMService()

        self._client = httpx.AsyncClient(
            transport=transport,
            timeout=httpx.Timeout(
                240.0,
                connect=10.0,
            ),
        )

        self._groq = (
            GroqLLMClient(self._client, key, self.model_name)
            if self.provider == "groq"
            else None
        )

        self._closed = False
        self._close_task: asyncio.Task | None = None

    @property
    def ready(self) -> bool:
        return not self._closed

    async def check_provider(self) -> bool:
        if not self.ready:
            return False

        if self._groq is None:
            return True

        return await self._groq.available()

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

    async def translate_for_retrieval(self, query: str) -> str | None:
        """Translate the full query for retrieval, without answering it."""
        if not self.ready:
            return None

        instruction = (
            "Translate the following text into English. "
            "Preserve all skills, tools, experiences and the final question. "
            "Do not answer, summarize or add information. "
            "Return only the complete English translation.\n\n" + query
        )

        if self._groq is not None:
            translated = await self._groq.translate(instruction)

            if translated and translated != query.strip():
                return translated

            return None

        payload = {
            "model": self.model_name,
            "prompt": instruction,
            "stream": False,
            "options": {
                "temperature": 0,
                "num_ctx": 4096,
                "num_predict": 512,
            },
        }

        try:
            async with asyncio.timeout(60):
                response = await self._client.post(
                    OLLAMA_URL,
                    json=payload,
                )
                response.raise_for_status()
                result = response.json()

            if not isinstance(result, dict):
                return None

            if result.get("error") or result.get("done") is not True:
                return None

            if result.get("done_reason") == "length":
                return None

            translated = result.get("response")

            if not isinstance(translated, str):
                return None

            translated = translated.strip()

            if not translated or translated == query.strip():
                return None

            return translated

        except (httpx.HTTPError, TimeoutError, ValueError):
            logger.warning("Query translation failed; using original query.")
            return None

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

        if self._groq is not None:
            async with aclosing(self._groq.stream(payload["prompt"])) as events:
                async for item in events:
                    yield item
            return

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


def is_french_query(query: str) -> bool:
    """Lightweight language heuristic for the French interface."""
    lowered = query.casefold()

    if any(
        char in lowered
        for char in "\u00e0\u00e2\u00e7\u00e9\u00e8\u00ea\u00eb\u00ee\u00ef\u00f4\u00f9\u00fb"
    ):
        return True

    words = set(re.findall(r"[^\W\d_]+", lowered))

    markers = {
        "quel",
        "quelle",
        "quels",
        "quelles",
        "comment",
        "bonjour",
        "competences",
        "metier",
        "metiers",
        "formation",
        "formations",
    }

    common = {
        "je",
        "mon",
        "mes",
        "des",
        "les",
        "une",
        "avec",
        "dans",
        "pour",
        "suis",
        "vous",
        "nous",
        "et",
        "que",
        "du",
        "aux",
    }

    return bool(words & markers) or len(words & common) >= 2


async def prepare_retrieval_query(
    query: str,
    llm_service: AsyncLLMService,
) -> tuple[str, float, str]:
    if not is_french_query(query):
        return query, 0.0, "not_needed"

    started = time.perf_counter()

    translated = await llm_service.translate_for_retrieval(query)

    duration = round((time.perf_counter() - started) * 1000, 2)

    if translated:
        return translated, duration, "translated"

    return query, duration, "fallback"
