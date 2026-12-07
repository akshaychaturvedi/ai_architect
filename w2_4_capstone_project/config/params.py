COLLECTION_NAME = "SAP_DOCS"
VECTOR_SIZE = 768
EMBED_MODEL = "ollama/nomic-embed-text"
EMBED_BATCH_SIZE = 768
RRF_K = 60
COMPLETION_MODEL = "ollama/llama3:latest"
API_BASE = "http://localhost:11434"
QDRANT_DB_PATH = "./db/qdrantdb"


MAX_CHUNK_LENGTH = 450
CHUNK_OVERLAP = 80

SQL_DB_NAME = 'chunks_state.db'
SQL_DB_PATH = "./db/sqldb"