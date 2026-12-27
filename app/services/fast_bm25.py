import numpy as np
from rank_bm25 import BM25Okapi


class FastBM25(BM25Okapi):
    """Exact BM25 scores using precomputed inverted postings."""

    def __init__(self, corpus):
        super().__init__(corpus)

        postings: dict[str, list[tuple[int, int]]] = {}

        for index, frequencies in enumerate(self.doc_freqs):
            for term, frequency in frequencies.items():
                postings.setdefault(term, []).append((index, frequency))

        self.postings = {}

        lengths = np.asarray(self.doc_len, dtype=np.float64)

        denominator = self.k1 * (1 - self.b + self.b * lengths / self.avgdl)

        for term, entries in postings.items():
            ids = np.asarray([entry[0] for entry in entries])

            frequencies = np.asarray(
                [entry[1] for entry in entries],
                dtype=np.float64,
            )

            weights = (self.idf.get(term) or 0.0) * (
                frequencies * (self.k1 + 1) / (frequencies + denominator[ids])
            )

            self.postings[term] = (ids, weights)

    def get_scores(self, query):
        scores = np.zeros(self.corpus_size, dtype=np.float64)

        for term in query:
            posting = self.postings.get(term)

            if posting is not None:
                ids, weights = posting
                scores[ids] += weights

        return scores
