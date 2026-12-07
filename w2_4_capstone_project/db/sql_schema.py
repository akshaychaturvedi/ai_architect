from datetime import datetime, timezone

from peewee import CharField, IntegerField, Model


class ChunkState(Model):
    # primary_key=True replaces Peewee's default auto-incrementing 'id'
    chunk_id = CharField(primary_key=True)
    chunk_hash = CharField()  # Peewee fields are NOT NULL by default
    source = CharField(index=True)  # Indexed for fast lookups by source file
    chunk_index = IntegerField()
    section_title = CharField(null=True)
    file_format = CharField(null=True)
    updated_at = CharField(default=lambda: datetime.now(timezone.utc).isoformat())

    class Meta:
        table_name = "chunk_state"  # Explicitly sets the SQLite table name
