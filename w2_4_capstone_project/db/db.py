import uuid

from config.logger import logger
from config.search_config import SearchConfig
from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct, VectorParams


class QdrantStore:
    def __init__(self, config: SearchConfig):
        self._config = config
        self._client = QdrantClient(path=self._config.qdrant_path)
        self._ensure_collection()

    def _ensure_collection(self):

        if not self._client.collection_exists(
            collection_name=self._config.collection_name
        ):
            logger.info(f"Creating Qdrant collection : {self._config.collection_name}")
            try:
                self._client.create_collection(
                    collection_name=self._config.collection_name,
                    vectors_config=VectorParams(
                        size=self._config.vector_size, distance=self._config.distance
                    ),
                )
            except Exception as e:
                logger.error(f"Error while creating collection - {e}")

    def upsert_chunks(self, chunks, vectors):
        points = [
            PointStruct(
                id=str(uuid.uuid5(uuid.NAMESPACE_DNS, chunk.chunk_id)),
                vector=vector["embedding"],
                payload=chunk.model_dump(),
            )
            for chunk, vector in zip(chunks, vectors["data"], strict=True)
        ]
        print(points)
        try:
            self._client.upsert(
                collection_name=self._config.collection_name, points=points
            )
        except Exception as e:
            logger.error(f"Failed to update the vectors with the error - {e}")
        finally:
            logger.info("Vector DB updated")

    def count(self):
        return self._client.count(
            collection_name=self._config.collection_name, exact=True
        ).count

    def search(self, query, limit):
        logger.info("Searching vector DB for the query")
        result = self._client.query_points(
            collection_name=self._config.collection_name,
            query=query,
            limit=limit,
            with_payload=True,
        )
        print(
            "collection count:",
            self._client.count(
                collection_name=self._config.collection_name,
                exact=True,
            ).count,
        )
        print("limit:", limit)
        print("query vector length:", len(query))
        if result.points:
            logger.info("Search vectors results found")
            return [point.id for point in result.points]
        else:
            logger.error("Failed to get search results")
            return []

    def close_qdrant_db(self):
        logger.info(
            f"Closing Qdrant DB for the collection : {self._config.collection_name}"
        )
        self._client.close()
