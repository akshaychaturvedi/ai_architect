from pathlib import Path

from config.chunk_config import ChunkingConfig
from config.exceptions import EmptyFolderError, FileReadError, IngestionPipelineError
from config.logger import logger
from db.sql_db import SQLStore
from f01_ingestion.ingestion import FolderIngestion
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

from f02_chunker.schema import ChunkMetadata, DataChunk


class Chunker:
    def __init__(self, folder_path, config: ChunkingConfig):
        self._folder_path = FolderIngestion(folder_path).folder_path
        self._max_chunk_length = config.max_chunk_length
        self._chunk_overlap = config.chunk_overlap
        self._step = self._max_chunk_length - self._chunk_overlap
        self._db = SQLStore()

    def _read_file_content(self, file_path: Path) -> str:

        logger.info("Reading file : %s", file_path.name)

        if file_path.exists():
            try:
                file_content = file_path.read_text(encoding="utf-8")
                return file_content
            except Exception as exc:
                raise FileReadError(
                    "Could not read the file : %s with error : %s", file_path.name, exc
                )

    def _split_document_text(self, file_content):
        headers_to_split_on = [
            ("#", "Document_Title"),
            ("##", "Section_Title"),
            ("###", "SubSection_Title"),
        ]

        markdown_splitter = MarkdownHeaderTextSplitter(
            headers_to_split_on=headers_to_split_on, strip_headers=False
        )
        md_header_splits = markdown_splitter.split_text(text=file_content)

        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self._max_chunk_length, chunk_overlap=self._chunk_overlap
        )

        return text_splitter.split_documents(md_header_splits)

    def _upsert_chunks_to_db(self, chunks: list[DataChunk]):
        logger.info("Establishing connection to DB %s", self._db._config.sql_db_name)
        self._db.connect_sql_db()

        self._db.create_tables()

        for chunk in chunks:
            try:
                self._db.upsert_chunk(
                    chunk_id=chunk.chunk_id,
                    chunk_hash=chunk.chunk_hash,
                    source=chunk.metadata.source,
                    chunk_index=chunk.metadata.chunk_index,
                    section_title=chunk.metadata.section_title,
                    file_format=chunk.metadata.file_format,
                )
                logger.info("Updated chunk %s in the database", chunk.chunk_id)
            except Exception as exc:
                logger.error(
                    "Failed to upsert chunk %s with error: %s", chunk.chunk_id, exc
                )

        logger.info("Number of chunks : %s", len(chunks))

    def generate_file_chunks(self):
        chunks = []
        for file_path in self._folder_path.iterdir():
            file_content = self._read_file_content(file_path=file_path)

            text_splits = self._split_document_text(file_content=file_content)

            for idx, split in enumerate(text_splits):
                metadata = ChunkMetadata(
                    source=str(file_path.name),
                    chunk_index=idx + 1,
                    document_title=split.metadata["Document_Title"],
                    section_title=split.metadata.get("Section_Title"),
                    file_format=file_path.suffix,
                )
                chunk = DataChunk(text=split.page_content, metadata=metadata)
                chunks.append(chunk)

        if chunks:
            self._upsert_chunks_to_db(chunks=chunks)

        return chunks


if __name__ == "__main__":
    BASE_DIR = Path(__file__).resolve().parent.parent
    folder_path = BASE_DIR / "sap_docs"

    try:
        chunker = Chunker(folder_path=folder_path, config=ChunkingConfig())
        logger.info("Running chunker file %s", chunker._folder_path)
        chunker.generate_file_chunks()
    except IngestionPipelineError as exc:
        logger.error("Ingestion failed: %s", exc)
