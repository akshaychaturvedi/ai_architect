# SAP S/4HANA Clean Core Extensibility Architecture Guide
**Document ID:** SAP-ARCH-CC-01 | **Module:** S/4HANA Core / ABAP Cloud | **Release:** S/4HANA 2025/2026

## 1. Clean Core Strategy Overview
Clean Core keeps the SAP S/4HANA core free of invasive modifications so quarterly and annual upgrades execute with minimal regression testing. Extensions must consume released SAP APIs and extension points rather than accessing internal database tables directly.

### 1.1 Clean Core Extensibility Levels (A to D)
| Level | Classification | Allowed Technologies | Upgrade Stability |
|---|---|---|---|
| Level A | Clean Core Compliant | Key User Extensibility, ABAP Cloud (Tier 1), Side-by-Side SAP BTP (CAP / Build) | Highest — Zero upgrade disruption |
| Level B | Classic API Usage | Released Classic APIs and documented BAdIs in S/4HANA Cloud Private Edition | High — Governed by SAP deprecation lifecycle |
| Level C | Internal Object Access | Unreleased SAP internal tables/functions wrapped via Tier 2 Cloud API Enablement | Moderate — Requires ATC check during upgrades |
| Level D | Non-Compliant Legacy | Core modifications, implicit enhancements, direct writes to SAP standard tables | Low — High technical debt and upgrade risk |

## 2. Key User vs. Developer vs. Side-by-Side Extensibility
1. **Key User Extensibility (In-App):** Custom fields, business logic, and CDS view extensions built directly in Fiori apps without transportable ABAP code.
2. **Developer Extensibility (ABAP Cloud / Tier 1):** On-stack ABAP development using restricted ABAP language versions and released local APIs (`I_*` CDS views, RAP business objects).
3. **Side-by-Side Extensibility (SAP BTP):** Decoupled applications built on SAP Cloud Application Programming Model (CAP) or SAP Build, communicating via OData V4 and SAP Event Mesh.

```abap
" Example: ABAP Cloud released CDS view consumption (Level A compliant)
SELECT SalesOrder, SoldToParty, TotalNetAmount, TransactionCurrency
  FROM I_SalesOrderTP
  WHERE OverallSDProcessStatus = 'B'
  INTO TABLE @DATA(lt_open_orders).
```

## 3. Governance with ABAP Test Cockpit (ATC)
Before releasing transports in S/4HANA, architects must run ATC check variant `ABAP_CLOUD_READINESS` to block direct reads on tables such as `VBAK`, `VBAP`, or `MARA` inside Tier 1 packages.
