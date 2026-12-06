# SAP Integration Suite: IDoc Modernization & Event Mesh Patterns
**Document ID:** SAP-INT-CPI-06 | **Module:** Integration / Basis | **T-Codes:** WE02, WE20, BD87, SM58

## 1. Transitioning from Point-to-Point IDocs to Event-Driven Architecture
Traditional ALE/IDoc interfaces rely on RFC destinations (`SM59`), partner profiles (`WE20`), and transactional RFC queues (`SM58`). While reliable for high-volume batch EDI (`ORDERS05`, `INVOIC02`), point-to-point IDocs tightly couple sender and receiver systems.

## 2. Standard IDoc Monitoring & Reprocessing Transactions
| T-Code | Description | Operational Usage |
|---|---|---|
| `WE02` / `WE05` | IDoc List & Status Monitor | Inspect status `51` (Application document not posted) and status `64` (IDoc ready to be transferred) |
| `BD87` | Status Monitor for ALE Messages | Reprocess failed inbound/outbound IDocs after fixing master data or locking issues |
| `WE20` | Partner Profiles | Configure logical systems, message types, and inbound process codes |

## 3. Hybrid Integration Blueprint on SAP BTP
For new S/4HANA integrations, use **SAP Cloud Integration (CPI)** to bridge legacy IDoc/RFC adapters with **SAP Event Mesh** topics (`ce/sap/s4/beh/salesorder/v1/...`), enabling multiple downstream consumers—including AI agents—to subscribe without modifying S/4HANA.
