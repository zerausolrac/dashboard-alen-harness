# TeamPulse Analytics — Grupo AlEn (Harness Engineering for Claude Code)

[![Harness Engineering](https://img.shields.io/badge/Harness-Claude%20Code-blueviolet)](https://docs.anthropic.com)
[![Spec-Driven Development](https://img.shields.io/badge/Methodology-Spec--Driven%20Development-green)](specs/SPEC.md)
[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](pyproject.toml)
[![Framework](https://img.shields.io/badge/Backend-FastAPI-009688)](src/api/)
[![Frontend](https://img.shields.io/badge/Frontend-Next.js-black)](src/frontend/)

An enterprise-grade analytics platform harness engineered for Claude Code, built around **Spec-Driven Development (SDD)**. The platform models Grupo AlEn's SAP ERP data (Sales, Logistics, Inventory) into a Google BigQuery Analytics Mart and BigQuery ML models, exposed through a secure FastAPI backend with strict multi-tenant Row-Level Security (RLS) and server-side Role-Based Access Control (RBAC), designed to serve an executive Next.js analytics dashboard.

---

## 1. Core Principles & Governance

This repository adheres strictly to **Harness Engineering** guidelines defined in [`AGENTS.md`](AGENTS.md) and [`CLAUDE.md`](CLAUDE.md):

1. **Spec-Driven Development (SDD):**
   - Zero improvisation: No code in `src/` is written without explicit traceability to [`specs/SPEC.md`](specs/SPEC.md) and [`specs/ARCHITECTURE_PLAN.md`](specs/ARCHITECTURE_PLAN.md).
2. **BigQuery & SAP Guardrails:**
   - **Multi-Tenant Isolation:** Every SQL query against `alen_analytics_mart` and `alen_ml_models` must enforce tenant predicates (`tenant_id` / `vkorg`) and honor channel separation (`B2B` vs. `B2C`).
   - **Schema Integrity:** Column names, table names, and metric formulas must strictly match [`docs/okf/sap_bigquery_ontology.yaml`](docs/okf/sap_bigquery_ontology.yaml). No synthetic or invented columns are permitted.
3. **Server-Side RBAC:**
   - Role verification (`Owner`, `Admin`, `Analyst`, `Viewer`) occurs exclusively on the backend. `Viewer` accounts are constrained to exactly one assigned sales organization (`vkorg`).
4. **Automated Alignment Protocol:**
   - Before committing or concluding changes, run the baseline verification hook:
     ```bash
     ./.claude/hooks/verify_spec_alignment.sh
     ```

---

## 2. Workspace Structure

```text
dashboard-alen-harness/
├── .claude/                             # Claude Code configuration & harness assets
│   ├── hooks/
│   │   └── verify_spec_alignment.sh     # Bash verification gate for harness artifacts
│   └── skills/
│       └── bq-analytics-architect/      # BigQuery architect agent skill (partitioning, clustering, views)
├── AGENTS.md                            # Agent governance & execution rules
├── CLAUDE.md                            # Project-level developer instructions
├── specs/                               # System architecture & technical specifications
│   ├── ARCHITECTURE_PLAN.md             # High-level architecture decisions (A1–A12)
│   └── SPEC.md                          # Comprehensive specification & contracts (§1–§12)
├── docs/                                # Business & data model documentation
│   ├── business/
│   │   └── grupo_alen_portfolio.md      # Grupo AlEn business portfolio, brands, plants, & SAP codes
│   └── okf/
│       └── sap_bigquery_ontology.yaml   # Single Source of Truth ontology for SAP tables & Mart views
├── scripts/                             # BigQuery DDL, synthetic data generator, & ML scripts
│   ├── bigquery/
│   │   ├── 01_create_datasets_and_sap_data.py # Synthetic SAP generator (deterministic, seasonal, cross-sell)
│   │   ├── 02_analytics_mart_views.sql        # Analytics Mart views (Daily sales, affinity, stock, routes)
│   │   └── run_sql.py                         # Utility runner for BigQuery SQL scripts
│   └── ml/
│       ├── 02_train_bqml_models.sql           # BigQuery ML training (ARIMA_PLUS demand, XGBoost propensities)
│       └── 02_views_and_bqml_models.sql       # Reference consolidated views & model statements
├── src/                                 # Application source code
│   ├── api/                             # FastAPI backend application
│   │   ├── core/                        # Tenant query guard, BigQuery client, Cloud Storage, errors
│   │   ├── repositories/                # Data access layers
│   │   ├── routers/                     # Endpoint routers (sales, logistics, supply, ai, exports, me)
│   │   ├── schemas/                     # Pydantic request/response schemas
│   │   ├── services/                    # Business logic & metric calculations
│   │   ├── sql/                         # Parameterized SQL statements with mandatory tenant predicates
│   │   ├── config.py                    # Environment settings
│   │   ├── deps.py                      # Dependency injection container
│   │   └── main.py                      # FastAPI application entrypoint
│   ├── rbac/                            # Role-Based Access Control engine
│   │   ├── audit.py                     # Audit logging interface & sinks
│   │   ├── endpoint_policy.py           # Route-to-permission mapping
│   │   ├── identity.py                  # Token verification & user directory
│   │   ├── permissions.py               # Permission definitions & role-permission matrices
│   │   ├── policy.py                    # Authorization evaluator
│   │   ├── roles.py                     # System roles (Owner, Admin, Analyst, Viewer)
│   │   └── tenant_scope.py              # Tenant scope resolution & validation
│   └── frontend/                        # Next.js frontend workspace (clean starting stage)
│       ├── src/                         # React components, dashboard views, & hooks
│       ├── public/                      # Static assets
│       ├── package.json                 # Node dependencies
│       ├── tsconfig.json                # TypeScript configuration
│       └── next.config.ts               # Next.js configuration
├── tests/                               # Comprehensive test suite
│   ├── api/                             # API contract & schema validation tests
│   ├── data/                            # Static SQL checks, ontology verification, & generator rules
│   ├── e2e/                             # End-to-end demo and integration test flows
│   ├── security/                        # RBAC, tenant isolation, and identity security tests
│   ├── unit/                            # Service and core utility unit tests
│   ├── conftest.py                      # Pytest fixtures & test container configuration
│   ├── fakes.py                         # Test doubles for BigQuery and Cloud Storage
│   └── sample_rows.py                   # Mock database fixtures
├── config/                              # Configuration templates
│   └── dev/
│       └── tokens.example.json          # Example bearer tokens for local development
├── pyproject.toml                       # Python project configuration & dependencies
└── .gitignore                           # Git ignore rules for Python, Next.js, and local caches
```

---

## 3. Getting Started

### Prerequisites
- **Python:** 3.11 or higher
- **Node.js:** 18.x or 20.x (with npm)
- **Google Cloud SDK (`gcloud`):** Optional for local development; required if running against real BigQuery instances.

### 3.1 Backend & Environment Setup

1. **Create and activate a virtual environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   pip install --upgrade pip
   pip install -e ".[dev]"
   ```

3. **Verify harness alignment:**
   ```bash
   ./.claude/hooks/verify_spec_alignment.sh
   ```

4. **Run the test suite:**
   ```bash
   # Run all unit, security, data, and contract tests (offline, no BigQuery credentials needed)
   pytest

   # Run with real BigQuery (requires valid GCP project with datasets created)
   GCP_PROJECT_ID=your-gcp-project pytest -m bigquery
   ```

5. **Start the API server locally:**
   ```bash
   uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
   ```
   Interactive Swagger documentation will be available at `http://localhost:8000/docs`.

### 3.2 Frontend Setup (Starting Stage)

The frontend is located in `src/frontend`. It is clean of prebuilt artifacts, ready for clean dependency installation:

```bash
cd src/frontend
npm install
npm run dev
```

The Next.js application will be available at `http://localhost:3000`.

---

## 4. Testing & Verification Architecture

The test suite enforces the Harness Engineering contract across four distinct dimensions:

| Test Suite | Purpose | Execution |
| :--- | :--- | :--- |
| `tests/data/test_sql_static.py` | Verifies that all SQL files query **only** views and columns documented in `sap_bigquery_ontology.yaml`. | Offline |
| `tests/data/test_synthetic_generator.py` | Validates data generation rules (seasonality, churn rates, market basket lift > 1.2). | Offline |
| `tests/security/test_tenant_isolation_api.py` | Proves that users cannot view data belonging to sales organizations outside their scope. | Offline |
| `tests/security/test_endpoint_rbac.py` | Evaluates permission matrices across all API routes for every role (`Owner`, `Admin`, `Analyst`, `Viewer`). | Offline |
| `tests/api/test_contracts.py` | Validates JSON responses against OpenAPI/Pydantic schemas. | Offline |
| `tests/data/test_bq_integrity.py` | Reconciles raw SAP data against analytics mart totals on real Google Cloud BigQuery. | Online (`-m bigquery`) |

---

## 5. Deployment & Publishing

This repository is prepared as a clean initial template:
- All build outputs (`.next`, `node_modules`, caches, `.DS_Store`) have been purged.
- Environment variables and local secrets (`.env.local`, `config/dev/*.local.json`) are excluded via `.gitignore`.
- Baseline alignment passes cleanly.

To publish to your remote GitHub repository:

```bash
git init
git add .
git commit -m "feat: initial commit of TeamPulse Analytics harness workspace"
git branch -M main
git remote add origin <your-github-repo-url>
git push -u origin main
```

---

## 6. License & Attribution

Designed and engineered for **Grupo AlEn** analytics workflows under Spec-Driven Development (SDD) governance.
