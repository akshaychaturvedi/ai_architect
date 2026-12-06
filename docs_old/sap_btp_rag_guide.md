# SAP Enterprise Integration & AI Architecture Guide

## 1. S/4HANA Event-Driven Architecture with SAP Event Mesh
When integrating SAP S/4HANA with external cloud applications, architects must avoid synchronous RFC or REST calls inside transactional user exits (such as MV45AFZZ during VA01 sales order save). Synchronous outbound calls block the dialog work process, degrade UI response times, and risk data inconsistency if the external endpoint fails. Instead, S/4HANA should emit asynchronous Business Events (via RAP Business Events or Change Documents) to SAP Event Mesh on SAP BTP. Consumers subscribe to topics like `sap/s4/beh/salesorder/v1/SalesOrder/Created/v1` and process payloads reliably with dead-letter queues and exponential backoff retries.

## 2. SAP HANA Cloud Vector Engine vs External Vector Databases
SAP HANA Cloud includes a native Vector Engine supporting the `REAL_VECTOR` data type and cosine similarity functions (`COSINE_SIMILARITY`). Architects should choose HANA Cloud Vector Engine when embeddings must stay inside the SAP security boundary and require relational SQL joins with transactional ERP tables (e.g., filtering vector results by `BUKRS` company code or `VKORG` sales organization). Conversely, dedicated vector databases like Qdrant or pgvector are preferred for cloud-agnostic microservices, high-QPS workloads, or hybrid sparse+dense retrieval pipelines decoupled from ERP database licensing.

## 3. Security & Principal Propagation in SAP BTP
For AI agents invoking S/4HANA OData services on behalf of a business user, technical service accounts with broad `SAP_ALL` permissions violate audit and Segregation of Duties (SoD) policies. Architects must implement Principal Propagation using SAP BTP Destination Service, XSUAA OAuth 2.0 JWT tokens, and SAP Cloud Connector. This ensures the user's actual identity flows from the AI front-end through BTP to S/4HANA, enforcing standard backend authorization objects (`V_VBAK_VKO`, `F_BKPF_BUK`) automatically.

## 4. Handling SAP Transaction Codes and Technical Identifiers in Search
Standard dense vector embeddings compress conceptual meaning into floating-point vectors, which often causes poor recall on exact SAP transaction codes (such as `VKM3`, `VL01N`, `F110`), custom Z-table names (`ZSD_CREDIT_LOG`), or error message IDs (`V1 311`). Production SAP RAG architectures solve this by combining dense semantic vector search with sparse lexical keyword search (BM25) using Reciprocal Rank Fusion (RRF), followed by a cross-encoder reranker.
