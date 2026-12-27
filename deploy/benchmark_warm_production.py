import json
import time
import uuid

from collections import Counter
from pathlib import Path

import httpx

baseline = json.loads(
    Path("data/benchmark/session7_production_e2e.json")
    .read_text(encoding="utf-8-sig")
)

session_id = str(uuid.uuid4())

counts = Counter()
first_token_ms = None
done_data = {}
answer = []

print("===== WARM PRODUCTION BENCHMARK =====")

with httpx.Client(
    base_url="http://127.0.0.1:8000",
    timeout=httpx.Timeout(300, connect=10)
) as client:

    start = time.perf_counter()

    with client.stream(
        "POST",
        "/api/v1/chat/stream",
        json={
            "session_id": session_id,
            "prompt": baseline["prompt"],
            "top_k": 2,
            "filters": {
                "title": "data analyst"
            }
        }
    ) as response:

        response.raise_for_status()

        event = None
        data_lines = []

        for line in response.iter_lines():

            if line.startswith("event:"):
                event = line[6:].strip()

            elif line.startswith("data:"):
                data_lines.append(line[5:].strip())

            elif not line and event:

                counts[event] += 1

                raw = "\n".join(data_lines)

                try:
                    data = json.loads(raw)
                except json.JSONDecodeError:
                    data = raw

                if event == "error":
                    raise RuntimeError(data)

                if event == "sources":
                    print("SOURCES RECEIVED")

                elif event == "token":

                    if first_token_ms is None:
                        first_token_ms = (
                            time.perf_counter() - start
                        ) * 1000

                        print(
                            "FIRST TOKEN:",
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
                    else:
                        fragment = str(data)

                    answer.append(fragment)
                    print(fragment, end="", flush=True)

                elif event == "done":
                    done_data = data
                    print("\nSTREAM COMPLETE")

                event = None
                data_lines = []

    total_ms = (time.perf_counter() - start) * 1000

    assert first_token_ms is not None
    assert counts["sources"] >= 1
    assert counts["token"] > 0
    assert counts["done"] == 1

    response = client.get(
        "/api/v1/history",
        params={"limit": 10, "offset": 0}
    )

    response.raise_for_status()

    conversation = next(
        (
            item
            for item in response.json()["items"]
            if item["session_id"] == session_id
        ),
        None
    )

    assert conversation is not None
    assert conversation["response"].strip()
    assert conversation["cited_chunk_ids"]

old_ttft = baseline["streaming"]["e2e_ttft_ms"]
old_total = baseline["streaming"]["e2e_total_ms"]

ttft_gain = (old_ttft - first_token_ms) / old_ttft * 100
total_gain = (old_total - total_ms) / old_total * 100

report = {
    "baseline": "session7_production_e2e.json",
    "condition": "preloaded_model",
    "session_id": session_id,
    "baseline_ttft_ms": old_ttft,
    "warm_ttft_ms": round(first_token_ms, 2),
    "ttft_improvement_percent": round(ttft_gain, 2),
    "baseline_total_ms": old_total,
    "warm_total_ms": round(total_ms, 2),
    "total_improvement_percent": round(total_gain, 2),
    "events": dict(counts),
    "sources": conversation["cited_chunk_ids"],
    "persisted": True,
    "server_done_event": done_data,
    "answer": conversation["response"]
}

output = Path("data/benchmark/session7_warm_e2e.json")

output.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print("\n===== BEFORE / AFTER =====")
print("Baseline TTFT:", old_ttft, "ms")
print("Warm TTFT:", round(first_token_ms, 2), "ms")
print("TTFT improvement:", round(ttft_gain, 2), "%")
print("Baseline total:", old_total, "ms")
print("Warm total:", round(total_ms, 2), "ms")
print("Total improvement:", round(total_gain, 2), "%")
print("Server metrics:", done_data)
print("Persistence: OK")
print("Evidence:", output)
print("WARM BENCHMARK COMPLETE")
