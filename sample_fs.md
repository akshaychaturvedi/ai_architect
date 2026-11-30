# Functional Specification: FS-SD-2026-089
**Title:** Automated Credit Hold Release & Real-Time Logistics Portal Sync
**Author:** Priya Nair (Senior SD Functional Consultant)
**System:** SAP S/4HANA 2023 FPS02 + SAP BTP Integration Suite

## 1. Business Background
Currently, when sales orders created via VA01 exceed a customer's credit limit in UKM_MY_DCDS, they are placed on a static credit block (VBUK-CMGST = 'B'). Credit analysts manually review orders once a day in VKM3. Because our e-commerce channel promises 24-hour dispatch from our Bengaluru and Pune plants, manual delays cause missed SLA penalties.

## 2. Functional Requirements
1. Whenever a sales order is saved in VA01 or changed in VA02 and hits a credit block, trigger an automated credit re-evaluation check.
2. Query the customer's real-time open receivables from FI (tables BSID / BSIK) and check if any overdue invoices older than 15 days exist.
3. If total order value is under INR 5,00,000 AND there are zero overdue invoices > 15 days, automatically remove the credit block using BAPI_SALESORDER_CHANGE.
4. Immediately after block release, push the order header and line items (VBAK, VBAP) via an outbound REST/OData call to our external 3PL Warehouse Management System (WMS) so picking can start.
5. Also send a summary email to the regional sales manager.

## 3. Technical & Non-Functional Notes
- Must run synchronously during sales order save so the customer gets instant confirmation on the web portal.
- No specific error handling or retry queue defined yet if the external 3PL WMS API is down.
- Authorization checks: Any user with VA01 access should be able to trigger the background release.
- Expected peak volume: 15,000 orders per hour during festive flash sales.
