from datetime import datetime, timezone

from peewee import SqliteDatabase

from db.config_data import DBConfig
from db.sql_schema import ChunkState


class SQLStore:
    def __init__(self, config: DBConfig | None = None):
        self._config = config or DBConfig()
        self._db = SqliteDatabase(self._config.sql_db_name)
        self._db.bind([ChunkState])

    # --- Connection & Setup ---

    def connect_sql_db(self) -> None:
        self._db.connect(reuse_if_open=True)

    def close_sql_db(self) -> None:
        if not self._db.is_closed():
            self._db.close()

    def create_tables(self) -> None:
        self._db.create_tables([ChunkState])

    # --- Read Operations ---
    def get_chunk(self, chunk_id: str) -> ChunkState | None:
        """Fetch a single chunk record by its primary key."""
        return ChunkState.get_or_none(ChunkState.chunk_id == chunk_id)

    def get_source_hashes(self, source: str) -> dict[str, str]:
        """Return {chunk_id: chunk_hash} for a source file to skip unchanged chunks."""
        query = ChunkState.select(
            ChunkState.chunk_id, ChunkState.chunk_hash
        ).where(ChunkState.source == source)
        return {row.chunk_id: row.chunk_hash for row in query}

    
    def get_tables(self) -> list[str]:
        """Return a list of all table names in the SQLite database."""
        return self._db.get_tables()

    def get_all_chunks(self) -> list[ChunkState]:
        """Return all rows from chunk_state ordered by source and index."""
        return list(
            ChunkState.select().order_by(
                ChunkState.source, ChunkState.chunk_index
            )
        )
    # --- Write & Upsert Operations ---
    def upsert_chunk(
        self,
        chunk_id: str,
        chunk_hash: str,
        source: str,
        chunk_index: int,
        section_title: str | None = None,
        file_format: str | None = None,
    ) -> None:
        """Insert a new chunk or update it if chunk_id already exists."""
        now = datetime.now(timezone.utc).isoformat()
        (
            ChunkState.insert(
                chunk_id=chunk_id,
                chunk_hash=chunk_hash,
                source=source,
                chunk_index=chunk_index,
                section_title=section_title,
                file_format=file_format,
                updated_at=now,
            )
            .on_conflict(
                conflict_target=[ChunkState.chunk_id],
                update={
                    ChunkState.chunk_hash: chunk_hash,
                    ChunkState.source: source,
                    ChunkState.chunk_index: chunk_index,
                    ChunkState.section_title: section_title,
                    ChunkState.file_format: file_format,
                    ChunkState.updated_at: now,
                },
            )
            .execute()
        )

    def upsert_many(self, chunks: list[dict]) -> None:
        """Bulk upsert a list of chunk dicts inside a single fast transaction."""
        if not chunks:
            return
        now = datetime.now(timezone.utc).isoformat()
        rows = [
            {
                "chunk_id": c["chunk_id"],
                "chunk_hash": c["chunk_hash"],
                "source": c["source"],
                "chunk_index": c["chunk_index"],
                "section_title": c.get("section_title"),
                "file_format": c.get("file_format"),
                "updated_at": now,
            }
            for c in chunks
        ]
        with self._db.atomic():
            ChunkState.replace_many(rows).execute()

    # --- Cleanup Operations ---
    def delete_stale_chunks(self, source: str, active_chunk_ids: list[str]) -> int:
        """Remove chunks for a source file that no longer exist after re-chunking."""
        query = ChunkState.delete().where(ChunkState.source == source)
        if active_chunk_ids:
            query = query.where(ChunkState.chunk_id.not_in(active_chunk_ids))
        return query.execute()

    def delete_by_source(self, source: str) -> int:
        """Delete all chunk records belonging to a deleted source file."""
        return (
            ChunkState.delete()
            .where(ChunkState.source == source)
            .execute()
        )

if __name__ == "__main__":
    import hashlib

    # Helper to compute deterministic SHA-256 hashes
    def sha256_text(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    source_file = "docs/getting_started.md"
    chunk_index = 0
    section_title = "Installations"
    chunk_text = "Run `pip install peewee` to install the library."

    # 1. Deterministic identity: (source, chunk_index, section_title)
    chunk_id = sha256_text(f"{source_file}:{chunk_index}:{section_title}")

    # 2. Content + metadata fingerprint
    chunk_hash = sha256_text(f"{chunk_text}:{section_title}:markdown")

    # 3. Connect, create table, insert, and verify
    store = SQLStore()
    store.create_tables()

    store.upsert_chunk(
        chunk_id=chunk_id,
        chunk_hash=chunk_hash,
        source=source_file,
        chunk_index=chunk_index,
        section_title=section_title,
        file_format="markdown",
    )

    print(store.get_tables())
    print(store.get_all_chunks())
    # Fetch the inserted record back to verify
    saved = store.get_chunk(chunk_id)
    if saved:
        print(f"Saved chunk_id : {saved.chunk_id}")
        print(f"Source         : {saved.source} (index {saved.chunk_index})")
        print(f"Section        : {saved.section_title}")
        print(f"Hash           : {saved.chunk_hash}")
        print(f"Updated at     : {saved.updated_at}")

