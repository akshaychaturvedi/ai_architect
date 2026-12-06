# ABAP RESTful Application Programming Model (RAP) & OData V4 Guide
**Document ID:** SAP-DEV-RAP-07 | **Module:** ABAP / Fiori | **T-Codes:** SEGW, /IWFND/MAINT_SERVICE, /IWFND/V4_ADMIN

## 1. RAP Architecture Stack
The ABAP RESTful Application Programming Model (RAP) is SAP's strategic standard for building Fiori Elements apps and OData V4 Web APIs on S/4HANA and SAP BTP ABAP Environment:
* **Data Modeling & Behavior:** Core Data Services (CDS) views (`I_*` interface views and `C_*` consumption views) paired with Behavior Definitions (BDEF) implementing transactional create, update, delete, and custom actions.
* **Service Definition & Binding:** Exposes business objects as OData V2/V4 UI services or headless Web APIs (`OData V4 - Web API`).

## 2. Publishing OData V4 Services
Unlike legacy `SEGW` Gateway projects activated in `/IWFND/MAINT_SERVICE`, OData V4 service bindings are published in `/IWFND/V4_ADMIN` (or directly via ADT Service Binding editor in Eclipse).

```abap
managed implementation in class zbp_i_credit_exception unique;
strict ( 2 );

define behavior for ZI_CreditException alias CreditException
persistent table zcredit_exc
lock master
authorization master ( instance )
{
  create;
  update;
  action approveRelease result [1] $self;
}
```
