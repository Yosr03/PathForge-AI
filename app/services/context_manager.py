from typing import Any

from app.services.llm_service import (
    LLMService,
    context_excerpt,
)

MAX_PROMPT_BYTES = 9000
MAX_CONTEXT_CHUNKS = 5


def select_context(query, documents):

    builder = LLMService()
    selected: list[dict[str, Any]] = []

    for document in documents:
        if len(selected) >= MAX_CONTEXT_CHUNKS:
            break

        candidate = {
            **document,
            "text": context_excerpt(document["text"]),
        }

        proposed = selected + [candidate]

        prompt = builder.build_prompt(
            query,
            proposed,
        )

        if len(prompt.encode("utf-8")) > MAX_PROMPT_BYTES:
            break

        selected.append(candidate)

    return selected
