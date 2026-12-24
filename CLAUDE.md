# AGENTS & HARNESS GOVERNANCE (TeamPulse Analytics - Grupo AlEn)

## 1. Guiding Principle: Spec-Driven Development (SDD)
- **No Improvisation:** No code in `src/` may be written without explicit traceability to `specs/SPEC.md`.
- **Mandatory Execution Order:**
  1. Verify schema and business rules in `docs/okf/` and `docs/business/`.
  2. Validate and execute data scripts in `scripts/bigquery/` and `scripts/ml/`.
  3. Implement API contracts and RBAC in `src/api/` and `src/rbac/`.
  4. Build UI components in `src/frontend/` strictly adhering to contracts.
  5. Run the test suite in `tests/` before marking any task as complete.

## 2. Security and Data Guardrails (BigQuery & SAP)
- **Multi-Tenant Isolation:** Every SQL query against `alen_analytics_mart` must filter by `tenant_id` or `vkorg` (Sales Organization) and respect the channel (`B2B` vs `B2C`).
- **Server-Side RBAC:** Role validation (`Owner`, `Admin`, `Analyst`, `Viewer`) occurs exclusively in the backend.
- **Schema Integrity:** Never invent columns or metrics outside those defined in `docs/okf/sap_bigquery_ontology.yaml`.

## 3. Verification Protocol (Harness Hooks)
- Before finalizing any change, execute `./.claude/hooks/verify_spec_alignment.sh`.
