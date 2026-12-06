# SAP Datasphere & SAP Business Data Cloud Semantic Architecture
**Document ID:** SAP-DATA-DSP-09 | **Module:** SAP Datasphere / Analytics | **Release:** 2026

## 1. Business Data Fabric Principles
SAP Datasphere (part of SAP Business Data Cloud) preserves business context, hierarchies, and semantic definitions from S/4HANA without flattening tables into raw data lake files. Isolated **Spaces** separate Finance, Supply Chain, and HR workloads with dedicated storage and compute quotas.

## 2. Semantic Onboarding & Data Access Controls
* **Replication Flows:** Lightweight change-data-capture (CDC) replication from S/4HANA CDS views (`ABAP_CDS` reader) into Datasphere local tables.
* **Analytic Models:** Multi-dimensional star-schema models exposing measures, hierarchies, and restricted key figures to SAP Analytics Cloud (SAC) and AI grounding pipelines.
* **Data Access Controls (DAC):** Row-level authorization rules enforced dynamically on views so downstream AI assistants inherit user-specific country, company code (`BUKRS`), or sales organization (`VKORG`) restrictions.
