# SAP S/4HANA Sales & Distribution (SD) Enhancement & BAPI Guide
**Document ID:** SAP-NOTE-SD-04 | **Module:** SD (Sales & Distribution) | **T-Codes:** VA01, VA02, VKM1

## 1. Legacy User Exits vs. Modern RAP / BAdI Extensions
In classic ECC and S/4HANA compatibility scope, `MV45AFZZ` (`USEREXIT_SAVE_DOCUMENT_PREPARE`) was widely used to validate sales orders during `VA01` and `VA02`. Under Clean Core guidelines, synchronous outbound HTTP/REST calls inside `MV45AFZZ` are strictly discouraged because network latency blocks the LUW (Logical Unit of Work) and risks database lock timeouts on `VBAK`.

## 2. Recommended Asynchronous Pattern
Instead of synchronous external calls during dialog save:
1. Capture the business event using **SAP S/4HANA Enterprise Event Enablement** (`SalesOrder.Changed` or `SalesOrder.Created`).
2. Publish the event asynchronously to **SAP Event Mesh** or **SAP Integration Suite (Advanced Event Mesh)**.
3. Process credit or external enrichment on SAP BTP and write back via released OData API `API_SALES_ORDER_SRV` or `BAPI_SALESORDER_CHANGE`.

## 3. Key SD Transactions & Standard Objects
| Object / T-Code | Type | Purpose |
|---|---|---|
| `VA01` / `VA02` | Transaction | Create / Change Sales Order |
| `VKM1` | Transaction | Blocked SD Documents (Credit Management review) |
| `BAPI_SALESORDER_CREATEFROMDAT2` | BAPI | Standard RFC interface for sales order creation |
| `BAPI_SALESORDER_CHANGE` | BAPI | Update sales order items, schedule lines, or delivery/billing blocks |
