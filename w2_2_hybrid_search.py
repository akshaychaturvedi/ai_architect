from litellm import embedding
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams
from rank_bm25 import BM25Okapi
from w2_1_chunker import Chunker


class QdrantDB:
    def __init__(self):
        self.path = "./qdrant_db"
        self.client = None
        self.collection_name = "SAP_DOCS"
        self.size = 768
        self.create_qdrant_collection()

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
        return embedding(model=self.model, input=query_prefix, api_base=self.api_base)['data'][0]['embedding']


if __name__ == "__main__":
    filepath = "./sap_btp_rag_guide.md"

    # Process data into chunks
    my_chunker = Chunker(filepath)
    chunks = my_chunker.chunk_content()

    process_data = ProcessData(chunks)
    points = process_data.prepare_db_collection_points()

    my_db = QdrantDB()
    my_db.add_vectors(points=points)

    query_1 = "How do we stop an AI agent from abusing SAP_ALL permissions?"
    query_2 = "What happens inside MV45AFZZ or ZSD_CREDIT_LOG?"
    
    query_embedding = process_data.create_query_embeddings_using_llm(query=query_2)

    print(my_db.search_vectors(limit=4, query=query_embedding))
    
    my_db.close_qdrant_db()
