import json
import time
import uuid

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import httpx


BASE_URL = "http://127.0.0.1:8000"

URI = (
    "http://data.europa.eu/esco/occupation/"
    "d3edb8f8-3a06-47a0-8fb9-9b212c006aa2"
)

CHUNK_ID = "cad0425a-f24c-5fef-be66-c506e448f799"

SESSION_ID = str(uuid.uuid4())

PROMPT = (
    "I know Python, SQL and statistics. "
    "Which essential skills should I develop "
    "to prepare for a Data Analyst role?"
)


def main():

    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "environment": "docker-compose-production",
        "session_id": SESSION_ID,
        "prompt": PROMPT,
    }

    with httpx.Client(
        base_url=BASE_URL,
        timeout=httpx.Timeout(300, connect=10)
    ) as client:

        print("===== T1 - PRODUCTION HEALTH =====")

        response = client.get("/health")
        response.raise_for_status()

        health = response.json()

        assert health["status"] == "healthy"
        assert all(health["services"].values())

        report["health"] = health

        print("All backend services healthy: PASSED")

        print("\n===== T2 - FULL ESCO SOURCE =====")

        response = client.get(
            f"/api/v1/sources/{CHUNK_ID}"
        )

        response.raise_for_status()

        source = response.json()

        metadata = source["metadata"]

        assert metadata["title"].lower() == "data analyst"

        source_version = metadata.get(
            "source_version",
            source.get("source_version")
        )

        assert source_version == "1.2.1"

        content = next(
            (
                value for value in source.values()
                if isinstance(value, str)
                and value.startswith("Occupation: data analyst")
            ),
            None
        )

        assert content is not None, source.keys()
        assert len(content) == 1260

        report["source"] = {
            "chunk_id": CHUNK_ID,
            "title": metadata["title"],
            "version": source_version,
            "characters": len(content)
        }

        print("Source version:", source_version)
        print("Full content characters:", len(content))
        print("Full ESCO citation: PASSED")

        print("\n===== T3 - SKILL GAP =====")

        response = client.post(
            "/api/v1/profile/skill-gap",
            json={
                "occupation_uri": URI,
                "skills": [
                    "statistics",
                    "business intelligence",
                    "data visualization software"
                ]
            }
        )

        response.raise_for_status()

        gap = response.json()

        assert gap["essential"]["total"] == 36
        assert len(gap["essential"]["matched"]) == 3
        assert gap["essential"]["coverage_percent"] == 8.33

        report["skill_gap"] = {
            "essential_total": gap["essential"]["total"],
            "matched": len(gap["essential"]["matched"]),
            "coverage_percent": gap["essential"]["coverage_percent"]
        }

        print("Skill Gap coverage:", 8.33)
        print("Skill Gap: PASSED")

        print("\n===== T4 - REAL SSE STREAMING =====")
        print("Question:", PROMPT)
        print()

        counts = Counter()
        started = time.perf_counter()
        first_token_ms = None

        with client.stream(
            "POST",
            "/api/v1/chat/stream",
            json={
                "session_id": SESSION_ID,
                "prompt": PROMPT,
                "top_k": 2,
                "filters": {
                    "title": "data analyst"
                }
            }
        ) as response:

            response.raise_for_status()

            assert "text/event-stream" in (
                response.headers.get("content-type", "")
            )

            event_name = None
            data_lines = []

            for line in response.iter_lines():

                if line.startswith("event:"):
                    event_name = line[6:].strip()

                elif line.startswith("data:"):
                    data_lines.append(line[5:].strip())

                elif not line and event_name:

                    counts[event_name] += 1

                    raw = "\n".join(data_lines)

                    try:
                        data = json.loads(raw)
                    except json.JSONDecodeError:
                        data = raw

                    if event_name == "error":
                        raise RuntimeError(data)

                    if event_name == "token":

                        if first_token_ms is None:
                            first_token_ms = (
                                time.perf_counter() - started
                            ) * 1000

                            print(
                                "\nFIRST TOKEN:",
                                round(first_token_ms, 2),
                                "ms"
                            )

                        if isinstance(data, dict):

                            fragment = (
                                data.get("text")
                                or data.get("token")
                                or data.get("content")
                                or ""
                            )

                            print(fragment, end="", flush=True)

                        elif isinstance(data, str):
                            print(data, end="", flush=True)

                    elif event_name == "sources":
                        print("\n[SOURCES RECEIVED]\n")

                    elif event_name == "done":
                        print("\n[STREAM COMPLETE]")

                    event_name = None
                    data_lines = []

        total_ms = (time.perf_counter() - started) * 1000

        assert counts["token"] > 0, counts
        assert counts["sources"] >= 1, counts
        assert counts["done"] == 1, counts
        assert first_token_ms is not None

        report["streaming"] = {
            "events": dict(counts),
            "e2e_ttft_ms": round(first_token_ms, 2),
            "e2e_total_ms": round(total_ms, 2)
        }

        print("\nSSE events:", dict(counts))
        print("TTFT:", round(first_token_ms, 2), "ms")
        print("Total:", round(total_ms, 2), "ms")
        print("Real SSE streaming: PASSED")

        print("\n===== T5 - POSTGRESQL PERSISTENCE =====")

        response = client.get(
            "/api/v1/history",
            params={"limit": 10, "offset": 0}
        )

        response.raise_for_status()

        history = response.json()

        conversation = next(
            (
                item for item in history["items"]
                if item["session_id"] == SESSION_ID
            ),
            None
        )

        assert conversation is not None
        assert conversation["response"].strip()
        assert conversation["cited_chunk_ids"]

        report["persistence"] = {
            "conversation_id": conversation["id"],
            "answer_characters": len(conversation["response"]),
            "cited_chunk_ids": conversation["cited_chunk_ids"]
        }

        print("Conversation ID:", conversation["id"])
        print("Conversation persisted: PASSED")

    report["result"] = "5/5 PASSED"

    output = Path(
        "data/benchmark/session7_production_e2e.json"
    )

    output.parent.mkdir(parents=True, exist_ok=True)

    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("\n===== FINAL RESULT =====")
    print("5/5 PASSED")
    print("Evidence saved:", output)
    print("PRODUCTION E2E VALIDATED")


if __name__ == "__main__":
    main()
