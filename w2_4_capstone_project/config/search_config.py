from dataclasses import dataclass

from qdrant_client.models import Distance

from config import params


@dataclass(frozen=True)
class SearchConfig:
    qdrant_path: str = params.QDRANT_DB_PATH  # local on-disk Qdrant folder
    collection_name: str = params.COLLECTION_NAME
    vector_size: int = (
        params.VECTOR_SIZE
    )  # must match the embedding model's output size
    distance: Distance = (
        Distance.DOT
    )  # consider Distance.COSINE if vectors aren't normalised
    embed_model: str = params.EMBED_MODEL
    embed_api_base: str = params.API_BASE
    embed_batch_size: int = (
        params.EMBED_BATCH_SIZE
    )  # avoid sending hundreds of chunks in one request
    rrf_k: int = params.RRF_K  # standard RRF damping constant
    completion_model: str = params.COMPLETION_MODEL
    completion_api_base: str = params.API_BASE
