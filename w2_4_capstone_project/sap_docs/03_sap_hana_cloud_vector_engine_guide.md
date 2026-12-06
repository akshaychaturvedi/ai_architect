# SAP HANA Cloud Vector Engine Design & Sizing Guide
**Document ID:** SAP-ARCH-HANA-03 | **Module:** SAP HANA Cloud | **Release:** QRC 2/2026

## 1. Native Multi-Model Vector Storage
SAP HANA Cloud supports the `REAL_VECTOR` data type alongside relational tables, spatial data, and property graphs inside a single ACID-compliant database engine. Storing embeddings next to ERP master and transactional data eliminates ETL synchronization lag and enforces row-level SQL security automatically.

## 2. Vector Functions and Indexing
HANA Cloud provides built-in SQL vector similarity functions (`COSINE_SIMILARITY`, `L2DISTANCE`) and Hierarchical Navigable Small World (HNSW) vector indexes.

```sql
CREATE COLUMN TABLE SAP_ARCH_CHUNKS (
    CHUNK_ID NVARCHAR(64) PRIMARY KEY,
    DOC_SOURCE NVARCHAR(255),
    SECTION_TITLE NVARCHAR(255),
    SAP_MODULE NVARCHAR(64),
    CHUNK_TEXT NCLOB,
    EMBEDDING REAL_VECTOR(384)
);

CREATE HNSW VECTOR INDEX IDX_ARCH_EMBEDDING ON SAP_ARCH_CHUNKS (EMBEDDING)
    SIMILARITY FUNCTION COSINE_SIMILARITY
    BUILD CONFIGURATION '{"M": 16, "efConstruction": 200}';
```

## 3. SAP HANA Cloud Vector Engine vs. Standalone Vector DB (Qdrant)
* **Choose SAP HANA Cloud Vector Engine** when RAG queries require relational joins with live S/4HANA/Datasphere tables, strict SQL analytic privileges, and unified BTP governance.
* **Choose Qdrant** for lightweight local prototyping, high-throughput standalone vector workloads outside SAP BTP, or cost-sensitive edge/on-premise deployments without HANA Cloud entitlements.
