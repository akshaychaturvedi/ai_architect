import hashlib

from pydantic import BaseModel, Field, computed_field


class ChunkMetadata(BaseModel):
    source: str = Field(description="Name of the source document")
    chunk_index: int = Field(description="Position of the chunk within the document")
    document_title: str | None = Field(
        default=None, description="Title of the document, if any"
    )
    section_title: str | None = Field(
        default=None, description="Title of the section, if any"
    )
    file_format: str | None = Field(
        default=None, description="File format, e.g. pdf, docx, md"
    )


class DataChunk(BaseModel):
    text: str = Field(description="Raw text in the chunk")
    metadata: ChunkMetadata

    @computed_field
    @property
    def chunk_id(self) -> str:
        key = f"{self.metadata.source} | {self.metadata.chunk_index} | {self.metadata.section_title}".encode()
        return hashlib.sha256(key).hexdigest()
    
    @computed_field
    @property
    def chunk_hash(self) -> str:
        key = f"{self.text} | {self.metadata.model_dump(mode='json')}".encode()
        return hashlib.sha256(key).hexdigest()

    @computed_field
    @property
    def char_count(self) -> int:
        return len(self.text)
