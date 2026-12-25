from qdrant_client import AsyncQdrantClient

from app.services.rag_engine import COLLECTION
from app.core.retrieval_filters import build_qdrant_filter
from app.core.settings import settings


QDRANT_URL = settings.qdrant_url
QDRANT_TIMEOUT = 30
PAGE_SIZE = 256


def create_async_qdrant_client():

    return AsyncQdrantClient(
        url=QDRANT_URL,
        timeout=QDRANT_TIMEOUT,
    )


async def load_occupation_points(
    client: AsyncQdrantClient,
):

    info = await client.get_collection(
        COLLECTION
    )

    if info.points_count == 0:
        raise ValueError(
            "Qdrant collection is empty."
        )

    points = []
    seen_ids = set()
    seen_offsets = set()

    offset = None

    while True:

        page, next_offset = await client.scroll(
            collection_name=COLLECTION,
            scroll_filter=build_qdrant_filter(None),
            limit=PAGE_SIZE,
            offset=offset,
            with_payload=True,
            with_vectors=False,
        )

        for point in page:

            pid = str(point.id)

            if pid in seen_ids:
                raise RuntimeError(
                    f"Duplicate Qdrant point: {pid}"
                )

            seen_ids.add(pid)
            points.append(point)

        if next_offset is None:
            break

        if next_offset in seen_offsets:
            raise RuntimeError(
                "Repeated Qdrant pagination offset."
            )

        seen_offsets.add(next_offset)
        offset = next_offset

    if not points:
        raise ValueError(
            "No occupation points available."
        )

    return points
