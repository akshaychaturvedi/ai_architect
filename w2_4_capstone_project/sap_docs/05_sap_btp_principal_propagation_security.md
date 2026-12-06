# SAP BTP Destination Service & Principal Propagation Security Note
**Document ID:** SAP-SEC-BTP-05 | **Module:** BTP Security / Cloud Connector | **T-Codes:** SM59, STRUST

## 1. Why Technical Users with SAP_ALL Are Prohibited
Assigning `SAP_ALL` or broad dialog profiles to an AI agent's technical service user violates least-privilege principles and creates severe prompt-injection blast radius: any user interacting with the agent could read unauthorized HR, Finance, or Sales records.

## 2. End-to-End Principal Propagation Flow
To preserve user-level authorization checks (`AUTHORITY-CHECK` in S/4HANA):
1. **Frontend / Agent Gateway:** Authenticates the user via **XSUAA** or **IAS** and obtains a user JWT token.
2. **BTP Destination Service:** Configured with `Authentication = PrincipalPropagation` (or `OAuth2SAMLBearerAssertion`).
3. **SAP Cloud Connector:** Exchanges the short-lived token for a short-lived X.509 client certificate mapped to the user's backend S/4HANA identity (`CERTRULE`).
4. **S/4HANA Backend:** Executes OData/RFC calls strictly under the authenticated business user's role authorizations.

## 3. Troubleshooting Certificate Mapping
Verify trust certificates in transaction `STRUST` (SSL Server Standard) and confirm that the Cloud Connector system certificate is mapped in `CERTRULE` with matching email or user ID attributes.
