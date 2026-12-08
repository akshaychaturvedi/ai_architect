from config.logger import logger
from config.search_config import SearchConfig
from litellm import embedding


class EmbeddingClient:
    def __init__(self, config: SearchConfig):
        self._config = config or SearchConfig()

    def embed_documents(self, chunks):
        """Embed document chunks and return vectors"""
        logger.info(
            "Embedding document chunks using model: %s", self._config.embed_model
        )
        
        texts_to_embed = [
            f"search_document: Section {(getattr(chunk.metadata, 'section_title', None) or '').strip()} | {chunk.text.strip()}"
            for chunk in chunks
        ]
  
        return embedding(
            model=self._config.embed_model,
            input=texts_to_embed,
            api_base=self._config.embed_api_base,
        )

    def embed_query(self, query):
        logger.info(
            "Embedding query : %s using model: %s", query, self._config.embed_model
        )
        query_prefix = f"search_query: {query}"

        return embedding(
            model=self._config.embed_model,
            input=query_prefix,
            api_base=self._config.embed_api_base,
        )["data"][0]["embedding"]
