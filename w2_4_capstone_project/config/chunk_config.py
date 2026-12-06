from dataclasses import dataclass

from config import params


@dataclass(frozen=True)
class ChunkingConfig:
    max_chunk_length: int = params.MAX_CHUNK_LENGTH
    chunk_overlap : int = params.CHUNK_OVERLAP
