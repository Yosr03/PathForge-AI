from typing import Any

from qdrant_client.models import (
    Filter,
    FieldCondition,
    MatchValue,
)


ALLOWED_FILTERS = {
    "occupation_uri": str,
    "title": str,
    "source": str,
    "type": str,
    "chunk_index": int,
}


def validate_filters(
    filters: dict[str, Any] | None,
) -> dict[str, Any]:

    if filters is None:
        return {}

    if not isinstance(filters, dict):
        raise ValueError("Filters must be a dictionary.")

    validated = {}

    for key, value in filters.items():

        if key not in ALLOWED_FILTERS:
            raise ValueError(
                f"Unsupported metadata filter: {key}"
            )

        expected_type = ALLOWED_FILTERS[key]

        if type(value) is not expected_type:
            raise ValueError(
                f"Filter {key} must be "
                f"{expected_type.__name__}."
            )

        if isinstance(value, str):

            value = value.strip()

            if not value:
                raise ValueError(
                    f"Filter {key} cannot be empty."
                )

        if key == "chunk_index" and value < 0:
            raise ValueError(
                "chunk_index cannot be negative."
            )

        if key == "type" and value != "occupation":
            raise ValueError(
                "Only occupation documents are supported."
            )

        validated[key] = value

    return validated


def build_qdrant_filter(
    filters: dict[str, Any] | None = None,
) -> Filter:

    validated = validate_filters(filters)

    conditions = {
        "type": "occupation",
        **validated,
    }

    return Filter(
        must=[
            FieldCondition(
                key=key,
                match=MatchValue(value=value),
            )
            for key, value in conditions.items()
        ]
    )


def matches_filters(
    chunk: dict[str, Any],
    filters: dict[str, Any] | None = None,
) -> bool:

    validated = validate_filters(filters)

    for key, value in validated.items():

        internal_key = (
            "uri"
            if key == "occupation_uri"
            else key
        )

        if chunk.get(internal_key) != value:
            return False

    return True
