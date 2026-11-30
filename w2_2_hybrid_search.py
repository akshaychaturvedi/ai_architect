from dataclasses import dataclass
import re

from litellm import embedding
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams
from rank_bm25 import BM25Okapi
from w2_1_chunker import Chunker


# Dataclass - attributes are immutable by default meaning they will be instantiated once and values cannot be changed afterwards
@dataclass
class searchConfig:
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


class QdrantStore:
    def __init__(self, config:searchConfig):
        self._config = config
        self._client = QdrantClient(path=config.qdrant_path)
        # self.path = "./qdrant_db"
        # self.client = None
        # self.collection_name = "SAP_DOCS"
        # self.size = 768
        # self.create_qdrant_collection()

    def initialize_qdrant_db(self):
        # Persist data locally to a folder
        print("--------------Creating client for the qdrant DB--------------")
        self.client = QdrantClient(path=self.path)

    def close_qdrant_db(self):
        self.client.close()

    def create_qdrant_collection(self):
        self.initialize_qdrant_db()

        if not self.client.collection_exists(collection_name=self.collection_name):
            print("--------------Adding collection to the qdrant DB--------------")
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(size=self.size, distance=Distance.DOT),
            )

    def add_vector(self, id, vector, payload):
        self.client.upsert(
            collection_name=self.collection_name,
            points=[PointStruct(id=id, vector=vector, payload=payload)],
        )

    def add_vectors(self, points):
        try:
            print(
                "--------------Adding vector embeddings to the qdrant DB--------------"
            )
            self.client.upsert(collection_name=self.collection_name, points=points)
        except Exception as e:
            print(f"Load to DB failed - {e}")
        finally:
            print("--------------Data upload completed--------------")

    def search_vectors(self, query, limit):
        return self.client.query_points(
            collection_name=self.collection_name,
            query=query,
            limit=limit,
            with_payload=True,
        )


class ProcessData:
    def __init__(self, chunks):
        self.chunks = chunks
        self.model = "ollama/nomic-embed-text"
        self.api_base = "http://localhost:11434"

    def create_doc_embeddings_using_llm(self):
        # Prepare text for embedding (metadata is not required here, it will be send as payload)
        texts_to_embed = [
            f"search_document: Section {chunk.section_title.strip()} | {chunk.text.strip()}"
            for chunk in self.chunks
        ]
        return embedding(model=self.model, input=texts_to_embed, api_base=self.api_base)

    def prepare_db_collection_points(self):
        # Target - points=[PointStruct(id=id, vector=vector, payload=payload)

        vector_embeddings = self.create_doc_embeddings_using_llm()

        points = []
        for chunk, vector_embedding in zip(
            chunks, vector_embeddings["data"], strict=True
        ):
            points.append(
                PointStruct(
                    id=chunk.chunk_id,
                    vector=vector_embedding["embedding"],
                    payload=chunk.model_dump(),
                )
            )

        return points

    def create_query_embeddings_using_llm(self, query):
        query_prefix = f"search_query: {query}"
        return embedding(model=self.model, input=query_prefix, api_base=self.api_base)[
            "data"
        ][0]["embedding"]


class BM25Search:
    def __init__(self, chunks):
        self.chunks = chunks

    def tokenize_chunk_text(self):
        tokenized_text = [
            re.findall(r"\w+", f"{chunk.section_title} {chunk.text}".lower())
            for chunk in self.chunks
        ]
        return tokenized_text

    def get_index_tokenized_text(self):
        tokenized_text = self.tokenize_chunk_text()
        bm25_index = BM25Okapi(tokenized_text)
        return bm25_index

    def tokenize_query(self, query):
        return re.findall(r"\w+", query.lower())

    def get_relevance_score(self, tokenized_query, bm25_index):
        score = bm25_index.get_scores(tokenized_query)
        top_docs = bm25_index.get_top_n(tokenized_query, chunks, n=2)
        return top_docs

    def reciprocal_rank_fusion(
        vector_ranked_ids: list[int],  # e.g., [5, 6, 1, 3, ...] ordered best -> worst
        bm25_ranked_ids: list[int],  # e.g., [5, 1, 2, 6, ...] ordered best -> worst
        k: int = 60,
    ) -> list[tuple[int, float]]:
        rrf_scores: dict[int, float] = {}

        # 1. Add votes from Vector Search ranks (1-based indexing)
        for rank, chunk_id in enumerate(vector_ranked_ids, start=1):
            rrf_scores[chunk_id] = rrf_scores.get(chunk_id, 0.0) + 1.0 / (k + rank)

        # 2. Add votes from BM25 Keyword Search ranks (1-based indexing)
        for rank, chunk_id in enumerate(bm25_ranked_ids, start=1):
            rrf_scores[chunk_id] = rrf_scores.get(chunk_id, 0.0) + 1.0 / (k + rank)

        # 3. Sort chunk_ids by combined RRF score descending
        return sorted(rrf_scores.items(), key=lambda item: item[1], reverse=True)


if __name__ == "__main__":
    filepath = "./sap_btp_rag_guide.md"
    query_1 = "How do we stop an AI agent from abusing SAP_ALL permissions?"
    query_2 = "What happens inside MV45AFZZ or ZSD_CREDIT_LOG?"

    # Process data into chunks
    my_chunker = Chunker(filepath)
    chunks = my_chunker.chunk_content()

    process_data = ProcessData(chunks)
    points = process_data.prepare_db_collection_points()

    my_db = QdrantStore()
    my_db.add_vectors(points=points)

    query_embedding = process_data.create_query_embeddings_using_llm(query=query_1)
    qdrant_results = my_db.search_vectors(limit=len(chunks), query=query_embedding)
    print(qdrant_results)

    my_db.close_qdrant_db()

    my_bm25_search = BM25Search(chunks)

    bm25_results = my_bm25_search.get_relevance_score(
        bm25_index=my_bm25_search.get_index_tokenized_text(),
        tokenized_query=my_bm25_search.tokenize_query(query=query_1),
    )
    print(bm25_results)

    qdrant_ids = [point.id for point in qdrant_results.points]
    bm25_ids = [chunk.chunk_id for chunk in bm25_results]

    rrf_result = reciprocal_rank_fusion(
        bm25_ranked_ids=bm25_ids, vector_ranked_ids=qdrant_ids, k=60
    )
    print(rrf_result[:3])
