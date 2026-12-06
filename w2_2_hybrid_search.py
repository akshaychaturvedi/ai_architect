import re
from dataclasses import dataclass

from litellm import embedding
from logger import logger
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams
from rank_bm25 import BM25Okapi
from w2_1_chunker import Chunker


# Dataclass - attributes are immutable by default meaning they will be instantiated once and values cannot be changed afterwards
@dataclass(frozen=True)
class SearchConfig:
    qdrant_path: str = "./qdrant_db"  # local on-disk Qdrant folder
    collection_name: str = "SAP_DOCS"
    vector_size: int = 768  # must match the embedding model's output size
    distance: Distance = (
        Distance.DOT
    )  # consider Distance.COSINE if vectors aren't normalised
    embed_model: str = "ollama/nomic-embed-text"
    embed_api_base: str = "http://localhost:11434"
    embed_batch_size: int = 768  # avoid sending hundreds of chunks in one request
    rrf_k: int = 60  # standard RRF damping constant
    completion_model : str = "ollama/llama3:latest"


class QdrantStore:
    def __init__(self, config: SearchConfig):
        self._config = config
        self._client = QdrantClient(path=self._config.qdrant_path)
        self._ensure_collection()

    def _ensure_collection(self):

        if not self._client.collection_exists(
            collection_name=self._config.collection_name
        ):
            logger.info(
                f"..........Creating Qdrant collection {self._config.collection_name}.........."
            )
            try:
                self._client.create_collection(
                    collection_name=self._config.collection_name,
                    vectors_config=VectorParams(
                        size=self._config.vector_size, distance=self._config.distance
                    ),
                )
            except Exception as e:
                logger.error(
                    f"..........Error while creating collection - {e}.........."
                )

    def upsert_chunks(self, chunks, vectors):
        points = [
            PointStruct(
                id=chunk.chunk_id,
                vector=vector["embedding"],
                payload=chunk.model_dump(),
            )
            for chunk, vector in zip(chunks, vectors["data"], strict=True)
        ]
        try:
            self._client.upsert(
                collection_name=self._config.collection_name, points=points
            )
        except Exception as e:
            logger.error(
                f"..........Failed to update the vectors with the error - {e}.........."
            )
        finally:
            logger.info("..........Vector DB updated..........")

    def count(self):
        return self._client.count(
            collection_name=self._config.collection_name, exact=True
        ).count

    def search(self, query, limit):
        logger.info("..........Searching vector DB for the query..........")
        result = self._client.query_points(
            collection_name=self._config.collection_name,
            query=query,
            limit=limit,
            with_payload=True,
        )

        if result.points:
            logger.info("..........Search vectors results found..........")
            return [point.id for point in result.points]
        else:
            logger.warning("..........Failed to get search results..........")
            return []
            

    def close_qdrant_db(self):
        logger.info(
            f"..........Closing Qdrant DB for the collection {self._config.collection_name}.........."
        )
        self._client.close()


class EmbeddingClient:
    def __init__(self, config: SearchConfig):
        self._config = config or SearchConfig()

    def embed_documents(self, chunks):
        """Embed document chunks and return vectors"""
        logger.info("..........Embedding document chunks..........")
        texts_to_embed = [
            f"search_document: Section {chunk.section_title.strip()} | {chunk.text.strip()}"
            for chunk in chunks
        ]
        return embedding(
            model=self._config.embed_model,
            input=texts_to_embed,
            api_base=self._config.embed_api_base,
        )

    def embed_query(self, query):
        logger.info("..........Embedding query..........")
        query_prefix = f"search_query: {query}"
        return embedding(
            model=self._config.embed_model,
            input=query_prefix,
            api_base=self._config.embed_api_base,
        )["data"][0]["embedding"]


class BM25Retriever:
    def __init__(self, chunks):
        self._chunks = chunks
        self._chunk_ids = [chunk.chunk_id for chunk in chunks]
        self._index = BM25Okapi(
            [
                self._tokenize(f"{chunk.section_title} {chunk.text}".lower())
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


class HybridSearcher:
    def __init__(self, chunks, config: SearchConfig):
        self._config = config
        self._chunks = chunks
        self._store = QdrantStore(config=self._config)
        self._embedder = EmbeddingClient(config=self._config)
        self._bm25 = BM25Retriever(self._chunks)

    @classmethod
    def from_markdown(
        cls, filepath: str, config: SearchConfig | None = None
    ) -> "HybridSearcher":
        """Convenience constructor: chunk a markdown file, then build the searcher."""
        return cls(Chunker(filepath).chunk_content(), config)

    def index(self):
        if self._store.count() == len(self._chunks):
            logger.info(
                "..........Collection already indexed, skipping indexing.........."
            )
            return
        logger.info("..........Embedding query and updating vector DB..........")
        vectors = self._embedder.embed_documents(chunks=self._chunks)
        self._store.upsert_chunks(chunks=self._chunks, vectors=vectors)

    def search(self, query: str, top_k: int = 3):
        vector_hits = self._store.search(
            query=self._embedder.embed_query(query=query), limit=len(self._chunks)
        )

        bm25_hits = self._bm25.search(query=query)
        
        result = reciprocal_rank_fusion(vector_hits,bm25_hits)
        return result[:top_k]

    def close(self) -> None:
        self._store.close_qdrant_db()

    def __enter__(self) -> "HybridSearcher":
        return self

    def __exit__(self, *exc_info) -> None:
        self.close()

def reciprocal_rank_fusion(
    *ranked_id_lists, k: int = 60
) -> list[tuple[int, float]]:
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