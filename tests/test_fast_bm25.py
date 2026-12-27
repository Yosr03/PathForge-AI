import numpy as np
import pytest
from rank_bm25 import BM25Okapi

from app.services.fast_bm25 import FastBM25


@pytest.mark.parametrize(
    "query",
    [
        ["python", "sql"],
        ["data", "data"],
        ["unknown"],
        [],
        ["python", "statistics", "sql"],
    ],
)
def test_bm25_exact_equivalence(query):
    corpus = [
        ["python", "python", "sql"],
        ["data", "statistics"],
        ["python", "data"],
        ["sql", "data", "statistics"],
    ]

    expected = BM25Okapi(corpus).get_scores(query)
    actual = FastBM25(corpus).get_scores(query)

    np.testing.assert_allclose(actual, expected, rtol=1e-12, atol=1e-12)
