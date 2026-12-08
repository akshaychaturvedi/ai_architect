import re

from rank_bm25 import BM25Okapi


class BM25Retriever:
    def __init__(self, chunks):
        self._chunks = chunks
        self._chunk_ids = [chunk.chunk_id for chunk in chunks]
        self._index = BM25Okapi(
            [
                self._tokenize(f"{chunk.metadata.section_title} {chunk.text}".lower())
                for chunk in self._chunks
            ]
        )

    @staticmethod
    def _tokenize(text) -> str:
        return re.findall(r"\w+", text.lower())

    def search(self, query):
        score = self._index.get_scores(self._tokenize(query))
        ranked = sorted(
            [[c.chunk_id, s] for c, s in zip(self._chunks, score) if s > 0],
            key=lambda result: result[1],
            reverse=True
        )
        return [chunk_id for chunk_id, score in ranked]