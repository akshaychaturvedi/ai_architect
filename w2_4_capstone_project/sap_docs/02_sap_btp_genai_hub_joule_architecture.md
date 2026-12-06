# SAP BTP Generative AI Hub & Joule Reference Architecture
**Document ID:** SAP-ARCH-AI-02 | **Module:** SAP BTP / Business AI | **Release:** 2026

## 1. Architectural Layers of SAP Business AI
SAP Joule acts as the conversational copilot and agent orchestrator across S/4HANA, Ariba, SuccessFactors, and SAP Build Work Zone. Underneath Joule, SAP Business Technology Platform (BTP) provides the enterprise runtime:
* **SAP AI Core (Extended Plan):** Managed runtime hosting Generative AI Hub, model routing, and custom ML workloads isolated via Resource Groups.
* **Generative AI Hub:** Unified gateway offering enterprise access to foundation models with prompt shielding, PII data masking, and unified metering via SAP AI Units.
* **SAP HANA Cloud Vector Engine:** Native vector storage co-located with relational and graph data for low-latency Retrieval-Augmented Generation (RAG).

## 2. Joule Studio vs. Pro-Code Agents
| Pattern | Tooling | Interoperability Standard | Best Use Case |
|---|---|---|---|
| Low-Code Custom Skills | SAP Joule Studio | Native Joule Skills & Actions | Extending standard S/4HANA or Ariba workflows with guided prompts and OData actions |
| Pro-Code Multi-Step Agents | SAP Cloud SDK for AI / LangGraph | Agent-to-Agent (A2A) protocol + MCP | Complex cross-system reasoning, custom tool orchestration, and Human-in-the-Loop approvals |

## 3. Security & Identity Propagation
Joule requires trust configuration between **SAP Cloud Identity Services (IAS)**, the corporate Identity Provider (e.g., Microsoft Entra ID), and target S/4HANA tenants. Principal propagation ensures an AI agent executes OData calls using the end user's S/4HANA authorization context rather than a shared `SAP_ALL` technical user.
