# SAP S/4HANA Credit Management (FSCM) Architecture & Configuration
**Document ID:** SAP-FUNC-FSCM-08 | **Module:** FI-FSCM / SD | **T-Codes:** UKM_BP, UKM_CASE, VKM1, FD32

## 1. Replacement of Classic FI-AR Credit (FD32)
In SAP S/4HANA, classic FI-AR Credit Management (`FD32`, `F.28`, `KNKK`) is replaced by **SAP Credit Management (FIN-FSCM-CR)**. Business Partner credit profiles are maintained in transaction `UKM_BP` under role `UKM000` (SAP Credit Management).

## 2. Credit Exposure & Automated Block Rules
Credit exposure aggregates open orders, open deliveries, open billing documents, and open FI-AR items (`UKM_ITEM`). When a sales order exceeds the customer's credit limit or violates dynamic check rules (such as oldest open item overdue by > 15 days), S/4HANA sets overall credit status `B` (Check executed, document not OK) and creates a **Documented Credit Decision (DCD)** case manageable in `UKM_CASE` or `VKM1`.

## 3. Approval & Release Governance
1. Low-risk overrides within tolerance limits may be routed via SAP Build Process Automation workflow.
2. High-value blocked orders require Credit Controller review in `UKM_CASE` before releasing the credit block.
