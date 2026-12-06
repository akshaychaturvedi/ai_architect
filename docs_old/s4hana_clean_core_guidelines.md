# SAP S/4HANA Clean Core & Extensibility Guidelines

## 1. Three-Tier Extensibility Model
To keep S/4HANA upgrades seamless, architects enforce the Clean Core 3-Tier extensibility model. Tier 1 covers On-Stack Key User and Developer Extensibility using ABAP Cloud (released APIs and CDS views only, zero direct SELECT on core tables like VBAK or BSEG). Tier 2 wraps non-released classic objects in custom Tier-2 wrappers as a temporary bridge. Tier 3 covers Side-by-Side Extensibility on SAP BTP using CAP (Node.js/Java) or Python microservices communicating via released OData V4 APIs and SAP Event Mesh.

## 2. Migrating Legacy User Exits to RAP Business Events
Classic S/4HANA modifications inside includes like MV45AFZZ or EXIT_SAPLV01Z_001 create upgrade conflicts and tight coupling. Under Clean Core principles, synchronous custom logic inside save exits should be replaced by RAP (ABAP RESTful Application Programming Model) Business Events or SAP Application Interface Framework (AIF) asynchronous queues, decoupling external 3PL warehouse and e-commerce integrations from core ERP transaction commits.
