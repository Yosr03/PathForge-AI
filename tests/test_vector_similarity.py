import math

import pytest

from app.core.vector_similarity import cosine_similarity


def test_identical_vectors():

    assert cosine_similarity(
        [1, 2, 3],
        [1, 2, 3],
    ) == pytest.approx(1.0)


def test_opposite_vectors():

    assert cosine_similarity(
        [1, 2, 3],
        [-1, -2, -3],
    ) == pytest.approx(-1.0)


def test_orthogonal_vectors():

    assert cosine_similarity(
        [1, 0],
        [0, 1],
    ) == pytest.approx(0.0)


def test_non_normalized_vectors():

    assert cosine_similarity(
        [3, 0],
        [5, 0],
    ) == pytest.approx(1.0)


def test_known_cosine_value():

    assert cosine_similarity(
        [1, 0],
        [1, 1],
    ) == pytest.approx(
        1 / math.sqrt(2)
    )


def test_symmetry():

    q = [1, 2, 3]
    d = [4, 5, 6]

    assert cosine_similarity(
        q, d
    ) == pytest.approx(
        cosine_similarity(d, q)
    )


def test_1024_dimensions():

    q = [0.5] * 1024
    d = [0.25] * 1024

    assert cosine_similarity(
        q, d
    ) == pytest.approx(1.0)


@pytest.mark.parametrize(
    "q,d",
    [
        ([], []),
        ([1, 2], [1]),
        ([0, 0], [1, 2]),
        ([1, 2], [0, 0]),
        ([float("nan"), 1], [1, 2]),
        ([1, 2], [float("nan"), 1]),
        ([float("inf"), 1], [1, 2]),
        ([1, 2], [float("inf"), 1]),
    ],
)
def test_invalid_vectors(q, d):

    with pytest.raises(ValueError):
        cosine_similarity(q, d)


def test_original_vectors_not_modified():

    q = [1.0, 2.0]
    d = [3.0, 4.0]

    cosine_similarity(q, d)

    assert q == [1.0, 2.0]
    assert d == [3.0, 4.0]
