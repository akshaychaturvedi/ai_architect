# Enterprise AI Governance, Data Masking & EU AI Act Controls on SAP BTP
**Document ID:** SAP-GOV-AI-10 | **Module:** BTP Governance / Compliance | **Release:** 2026

## 1. Grounding & Data Privacy Controls in Generative AI Hub
Enterprise AI workloads processing SAP ERP data must enforce three runtime controls before invoking external foundation models:
* **Data Masking (SAP Data Privacy Integration):** Anonymizes or pseudonymizes PII fields (person names, email addresses, IBANs, tax IDs) prior to LLM inference and re-hydrates values in the response.
* **Prompt Injection Filtering:** Input/output content filters block jailbreak attempts and untrusted instructions embedded inside supplier emails or free-text order notes.
* **Zero Data Retention:** Commercial LLM endpoints routed through SAP Generative AI Hub operate under zero-data-retention agreements; prompts are never used to train foundation models.

## 2. EU AI Act & Audit Traceability
For high-impact enterprise workflows (such as automated credit decisions, HR screening, or supplier risk scoring), architects must maintain immutable audit logs capturing prompt inputs, retrieved document citations, model version, and Human-in-the-Loop approval timestamps.
