import json
import time
import uuid

from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


BASE = "http://qdrant:6333"
COLLECTION = "pathforge_esco_256"
EXPECTED_POINTS = 5182
PATH = f"/collections/{COLLECTION}"


def get_collection():
    try:
        with urlopen(BASE + PATH, timeout=10) as response:
            return json.load(response)["result"]

    except HTTPError as exc:
        if exc.code == 404:
            return None

        raise


def validate(info):
    assert info is not None

    vectors = info["config"]["params"]["vectors"]

    assert int(info["points_count"]) == EXPECTED_POINTS
    assert vectors["size"] == 1024
    assert vectors["distance"].lower() == "cosine"
    assert info["status"] == "green"

    print("Collection:", COLLECTION)
    print("Points:", info["points_count"])
    print("Dimensions:", vectors["size"])
    print("Distance:", vectors["distance"])
    print("Status:", info["status"])


def restore():
    snapshot = Path("/snapshot/qdrant.snapshot")

    boundary = uuid.uuid4().hex

    header = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="snapshot"; '
        'filename="qdrant.snapshot"\r\n'
        "Content-Type: application/octet-stream\r\n\r\n"
    ).encode()

    footer = f"\r\n--{boundary}--\r\n".encode()

    request = Request(
        BASE + PATH + "/snapshots/upload?priority=snapshot&wait=true",
        data=header + snapshot.read_bytes() + footer,
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}"
        },
        method="POST"
    )

    with urlopen(request, timeout=600) as response:
        print("Snapshot upload status:", response.status)


if __name__ == "__main__":
    info = get_collection()

    if info is not None:
        validate(info)
        print("Existing valid collection preserved.")

    else:
        print("Restoring ESCO snapshot...")
        restore()

        for _ in range(60):
            info = get_collection()

            if (
                info
                and info.get("points_count") == EXPECTED_POINTS
                and info.get("status") == "green"
            ):
                break

            time.sleep(2)

        validate(info)

    print("QDRANT PRODUCTION READY")
