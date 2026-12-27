import asyncio
import json
import logging
import time
from collections.abc import AsyncGenerator
from typing import Any

import httpx

logger = logging.getLogger("pathforge.groq")

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
GROQ_DEFAULT_MODEL = "openai/gpt-oss-20b"
GROQ_MODELS = {
    "openai/gpt-oss-20b",
    "openai/gpt-oss-120b",
}


def seconds_to_ms(value: Any) -> float | None:
    if isinstance(value, (int, float)) and value >= 0:
        return round(value * 1000, 2)
    return None


class GroqLLMClient:
    def __init__(
        self,
        client: httpx.AsyncClient,
        api_key: str,
        model: str,
    ) -> None:
        self.client = client
        self.model = model
        self._headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        self._health_checked_at = 0.0
        self._health_ok = False

    def payload(self, prompt: str, stream: bool) -> dict[str, Any]:
        return {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
            "reasoning_effort": "low",
            "include_reasoning": False,
            "max_completion_tokens": 512,
            "stream": stream,
        }

    async def available(self) -> bool:
        ttl = 60.0 if self._health_ok else 5.0

        if self._health_checked_at and time.monotonic() - self._health_checked_at < ttl:
            return self._health_ok

        try:
            response = await self.client.get(
                GROQ_BASE_URL + "/models",
                headers=self._headers,
                timeout=3.0,
            )
            response.raise_for_status()

            self._health_ok = any(
                item.get("id") == self.model for item in response.json()["data"]
            )

        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            self._health_ok = False

        self._health_checked_at = time.monotonic()
        return self._health_ok

    async def translate(self, instruction: str) -> str | None:
        try:
            async with asyncio.timeout(15):
                response = await self.client.post(
                    GROQ_BASE_URL + "/chat/completions",
                    headers=self._headers,
                    json=self.payload(instruction, False),
                    timeout=15.0,
                )
                response.raise_for_status()
                result = response.json()

            choice = result["choices"][0]

            if choice.get("finish_reason") != "stop":
                return None

            translation = choice["message"].get("content")

            if isinstance(translation, str) and translation.strip():
                return translation.strip()

        except (
            httpx.HTTPError,
            TimeoutError,
            ValueError,
            KeyError,
            IndexError,
            TypeError,
        ):
            logger.warning("Groq translation failed; using original query.")

        return None

    async def stream(
        self,
        prompt: str,
    ) -> AsyncGenerator[dict[str, Any], None]:
        started = time.perf_counter()
        first_token_ms = None
        completed = False
        had_text = False
        finish_reason = None
        usage: dict[str, Any] = {}
        model = self.model

        async with self.client.stream(
            "POST",
            GROQ_BASE_URL + "/chat/completions",
            headers=self._headers,
            json=self.payload(prompt, True),
            timeout=httpx.Timeout(30.0, connect=5.0),
        ) as response:
            response.raise_for_status()

            async for line in response.aiter_lines():
                if not line.startswith("data:"):
                    continue

                data = line[5:].strip()

                if data == "[DONE]":
                    completed = True
                    break

                chunk = json.loads(data)

                if chunk.get("error"):
                    raise RuntimeError("Groq generation failed.")

                model = chunk.get("model") or model

                received_usage = chunk.get("usage")

                if isinstance(received_usage, dict):
                    usage = received_usage

                groq_metadata = chunk.get("x_groq") or {}
                received_usage = groq_metadata.get("usage")

                if isinstance(received_usage, dict):
                    usage = received_usage

                for choice in chunk.get("choices", []):
                    finish_reason = choice.get("finish_reason") or finish_reason

                    fragment = choice.get("delta", {}).get("content")

                    if isinstance(fragment, str) and fragment:
                        if fragment.strip():
                            had_text = True
                            if first_token_ms is None:
                                first_token_ms = (time.perf_counter() - started) * 1000

                        yield {
                            "event": "token",
                            "data": {"text": fragment},
                        }

        if not completed or not had_text or finish_reason != "stop":
            raise RuntimeError("Incomplete Groq response.")

        yield {
            "event": "done",
            "data": {
                "model": model,
                "provider": "groq",
                "ttft_ms": (
                    round(first_token_ms, 2) if first_token_ms is not None else None
                ),
                "generation_ms": round(
                    (time.perf_counter() - started) * 1000,
                    2,
                ),
                "prompt_bytes": len(prompt.encode("utf-8")),
                "prompt_eval_count": usage.get("prompt_tokens"),
                "eval_count": usage.get("completion_tokens"),
                "done_reason": finish_reason,
                "ollama_timings_ms": {
                    "load": None,
                    "prompt_eval": None,
                    "eval": None,
                    "total": None,
                },
                "groq_timings_ms": {
                    "queue": seconds_to_ms(usage.get("queue_time")),
                    "prompt_eval": seconds_to_ms(usage.get("prompt_time")),
                    "eval": seconds_to_ms(usage.get("completion_time")),
                    "total": seconds_to_ms(usage.get("total_time")),
                },
            },
        }
