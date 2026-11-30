import math
from collections.abc import Sequence


def cosine_similarity(
    query_vector: Sequence[float],
    document_vector: Sequence[float],
) -> float:

    if len(query_vector) == 0:
        raise ValueError("Query vector cannot be empty.")

    if len(query_vector) != len(document_vector):
        raise ValueError("Vector dimensions must match.")

    q = [float(value) for value in query_vector]
    d = [float(value) for value in document_vector]

    if not all(math.isfinite(value) for value in q):
        raise ValueError("Invalid query vector.")

    if not all(math.isfinite(value) for value in d):
        raise ValueError("Invalid document vector.")

    q_norm = math.sqrt(
        math.fsum(value * value for value in q)
    )

    d_norm = math.sqrt(
        math.fsum(value * value for value in d)
    )

    if q_norm == 0 or d_norm == 0:
        raise ValueError("Zero-norm vectors are not supported.")

    dot_product = math.fsum(
        a * b for a, b in zip(q, d)
    )

    score = dot_product / (q_norm * d_norm)

    if not math.isfinite(score):
        raise ValueError("Invalid cosine similarity.")

    return max(-1.0, min(1.0, score))
