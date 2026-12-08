from config.logger import logger
from config.search_config import SearchConfig
from db.db import QdrantStore
import uuid
from f02_chunker.chunker import Chunker
from f03_embedding.embedder import EmbeddingClient
from f03_embedding.retriever import BM25Retriever


class HybridSearcher:
    def __init__(self, chunks, config: SearchConfig, mode: str = 'Hybrid'):
        self._config = config
        self._chunks = chunks
        self._mode = mode
        self._store = QdrantStore(config=self._config)
        self._embedder = EmbeddingClient(config=self._config)
        self._bm25 = BM25Retriever(self._chunks)

    @classmethod
    def from_markdown(
        cls, folder_path: str, config: SearchConfig | None = None
    ) -> "HybridSearcher":
        """Convenience constructor: chunk a markdown file, then build the searcher."""
        return cls(Chunker(folder_path).chunk_content(), config)

    def index(self):
        if self._store.count() == len(self._chunks):
            logger.info(
                "Collection already indexed, skipping indexing"
            )
            return
        logger.info('Indexing %d chunks into Qdrant collection: %s', len(self._chunks), self._config.collection_name)
        vectors = self._embedder.embed_documents(chunks=self._chunks)
        try:
            self._store.upsert_chunks(chunks=self._chunks, vectors=vectors)
        except Exception as e:
            logger.info('Error while inserting chunks into vector DB - %s', e)
        
    def search(self, query: str, top_k: int = 3):
        print(query)
        vector_hits = self._store.search(
            query=self._embedder.embed_query(query=query), limit=len(self._chunks)
        )
        if self._mode == 'Hybrid':
            bm25_hits = self._bm25.search(query=query)
            result = reciprocal_rank_fusion(vector_hits, bm25_hits)
            return result[:top_k]
        else:
            return vector_hits[:top_k]

    def close(self) -> None:
        self._store.close_qdrant_db()

    def __enter__(self) -> "HybridSearcher":
        return self

    def __exit__(self, *exc_info) -> None:
        self.close()


def reciprocal_rank_fusion(*ranked_id_lists, k: int = 60) -> list[tuple[int, float]]:
    """
    Combine any number of ranked ID lists (each ordered best -> worst).

    Each list gives an ID a score of 1 / (k + rank). Scores are summed across
    lists, so items ranked well by several retrievers rise to the top.
    Returns [(chunk_id, fused_score), ...] sorted best -> worst.
    """
    scores: dict[int, float] = {}
    for ranked_ids in ranked_id_lists:
        for rank, chunk_id in enumerate(ranked_ids, start=1):  # 1-based ranks
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda item: item[1], reverse=True)

if __name__ == "__main__":
    logger.info("..........Processing started..........")
    filepath = "./sap_btp_rag_guide.md"
    query_1 = "How do we stop an AI agent from abusing SAP_ALL permissions?"
    query_2 = "What happens inside MV45AFZZ or ZSD_CREDIT_LOG?"

    with HybridSearcher.from_markdown(
        filepath="./sap_btp_rag_guide.md", config=SearchConfig()
    ) as searcher:
        searcher.index()
        print(searcher.search(query=query_1))