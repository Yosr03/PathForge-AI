import pytest

from app.core.retrieval_filters import (
    validate_filters,
    build_qdrant_filter,
    matches_filters,
)


@pytest.mark.parametrize("filters", [None, {}])
def test_empty_filters(filters):

    assert validate_filters(filters) == {}


def test_valid_filters():

    filters = {
        "occupation_uri": "esco-test-uri",
        "title": "data analyst",
        "source": "ESCO v1.2.1",
        "type": "occupation",
        "chunk_index": 0,
    }

    assert validate_filters(filters) == filters


def test_strip_filter_value():

    assert validate_filters(
        {"title": "  data analyst  "}
    ) == {"title": "data analyst"}


@pytest.mark.parametrize(
    "filters",
    [
        {"country": "France"},
        {"category": "IT"},
        {"experience": 2},
        {"text": "Python"},
        {"title": 123},
        {"title": ""},
        {"title": "   "},
        {"chunk_index": -1},
        {"chunk_index": "0"},
        {"chunk_index": True},
        {"type": "job_offer"},
        {"source": None},
        ["title"],
    ],
)
def test_invalid_filters(filters):

    with pytest.raises(ValueError):
        validate_filters(filters)


def test_default_qdrant_filter():

    result = build_qdrant_filter()

    assert len(result.must) == 1
    assert result.must[0].key == "type"
    assert result.must[0].match.value == "occupation"


def test_combined_qdrant_filters():

    result = build_qdrant_filter(
        {
            "title": "data analyst",
            "chunk_index": 0,
        }
    )

    conditions = {
        condition.key: condition.match.value
        for condition in result.must
    }

    assert conditions == {
        "type": "occupation",
        "title": "data analyst",
        "chunk_index": 0,
    }


@pytest.fixture
def chunk():

    return {
        "point_id": "test-point-id",
        "uri": "esco-test-uri",
        "title": "data analyst",
        "source": "ESCO v1.2.1",
        "type": "occupation",
        "chunk_index": 0,
        "text": "Python and SQL skills",
    }


def test_matching_chunk(chunk):

    assert matches_filters(
        chunk,
        {"title": "data analyst"},
    )


def test_uri_mapping(chunk):

    assert matches_filters(
        chunk,
        {"occupation_uri": "esco-test-uri"},
    )


def test_non_matching_chunk(chunk):

    assert not matches_filters(
        chunk,
        {"title": "database developer"},
    )


def test_combined_matching_filters(chunk):

    assert matches_filters(
        chunk,
        {
            "title": "data analyst",
            "chunk_index": 0,
        },
    )


def test_combined_non_matching_filters(chunk):

    assert not matches_filters(
        chunk,
        {
            "title": "data analyst",
            "chunk_index": 1,
        },
    )


def test_no_filters(chunk):

    assert matches_filters(chunk, None)


def test_missing_metadata(chunk):

    del chunk["source"]

    assert not matches_filters(
        chunk,
        {"source": "ESCO v1.2.1"},
    )


def test_case_sensitive_filter(chunk):

    assert not matches_filters(
        chunk,
        {"title": "Data Analyst"},
    )
