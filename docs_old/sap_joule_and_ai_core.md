# SAP Business AI & Generative AI Hub Reference

## 1. SAP Generative AI Hub Architecture
SAP Generative AI Hub is part of SAP AI Core on SAP BTP. It acts as an enterprise LLM gateway providing unified API access to foundation models from OpenAI, Anthropic, Google Gemini, Mistral, and open-source models without requiring separate vendor contracts. Key architectural benefits include enterprise data privacy guarantees (zero data retention by model providers), centralized API key management via BTP Destinations, and built-in content filtering.

## 2. SAP Joule Extensibility with Joule Studio
SAP Joule is SAP's native copilot embedded across S/4HANA Cloud, SuccessFactors, and Ariba. When standard Joule capabilities do not cover a customer-specific process, architects extend Joule using Joule Studio on SAP Build. Custom Joule skills combine natural-language trigger descriptions, deterministic SAP Build Process Automation workflows, and OData/REST actions authenticated via Principal Propagation.

## 3. Grounding Service vs Custom RAG on BTP
For simple document Q&A over SharePoint or SAP Document Management Service (DMS) files, SAP AI Core's managed Document Grounding service provides out-of-the-box chunking and vector indexing. However, when an enterprise requires custom hybrid search (BM25 + dense vectors), fine-grained metadata filtering, or multi-step agentic tool orchestration, architects build custom RAG microservices using SAP HANA Cloud Vector Engine or Qdrant paired with Python frameworks.
