# ARCHITECTURE_PLAN.md — AlEn Analytics Hub

> Plan approved on 2026-12-16. Derived from `specs/SPEC.md` (single source of truth) and
> `docs/okf/sap_bigquery_ontology.yaml` (column authority). Any structural changes
> must be reflected here and in the SPEC first.

## 1. Active Decisions (Approved Defaults)

| # | Topic | Decision | Reversible |
|---|---|---|---|
| A1 | Naming Authority | The SPEC governs table, view, model, and column names. The ontology was expanded to cover it. | Yes |
| A2 | Session Endpoint | Added `GET /api/v1/me` (SPEC §11 Amendment E1). | Yes |
| A3 | Export Tracking | Added `GET /api/v1/exports/{job_id}` for asynchronous job notifications (SPEC §11 Amendment E2). | Yes |
| A4 | Identity | Bearer token. Production: Google ID Token (`AUTH_MODE=google`). Development/testing: static tokens (`AUTH_MODE=static`), forbidden if `APP_ENV=production`. | Yes |
| A5 | Viewer in DR-3 | SPEC §9 (RBAC matrix) takes precedence: Viewer **can** view Supply and Routes in read-only mode, scoped to their `vkorg`. | Yes |
| A6 | Inventory Tenant | MARD does not carry `vkorg`; the view derives it from the `vkorg` under which each material is sold. | Yes |
| A7 | vkorg → Channel | `1000` → B2C (Mexico), `2000` → B2B (Mexico), `3000` → B2C (Export: Pinalen, Cloralen, Lemi Shine, Xtra-Pine). | Yes |
| A8 | Forecast Horizon | Model forecasts 380 days (2026-12-17 → 2027-12-31). The API accepts `horizonte_dias` 1–380, default 90 (PG-3). | Yes |
| A9 | Export Format | `CSV` only (SPEC §7 and §9). | Yes |
| A10 | Stack | Backend: Python 3.12 + FastAPI + Pydantic v2 + `google-cloud-bigquery`. Frontend: Next.js + TypeScript + Tailwind + Recharts. | Yes |
| A11 | Volume | Cases (CJ) and Metric Tons (TON) are never summed together. The API reports volume broken down by unit. | No |
| A12 | vkorg Selection | All endpoints accept optional `vkorg` (`activeVkorg` in §8); it must belong to assigned vkorgs or return 403. | Yes |

## 2. Layers and Execution Order

0. **Data**: `docs/okf` → `scripts/bigquery/01_create_datasets_and_sap_data.py` →
   `scripts/bigquery/02_analytics_mart_views.sql` → `scripts/ml/02_train_bqml_models.sql`.
1. **RBAC**: `src/rbac/`
2. **API**: `src/api/`
3. **Frontend**: `src/frontend/`
4. **Tests**: `tests/` (`unit/`, `security/`, `api/`, `data/`, `e2e/`) + `src/frontend` (Vitest)

Request pipeline: `identity` → `require_permission` → `tenant_scope` → service →
repository (`tenant_query`) → BigQuery → `audit`.

## 3. Traceability

| DR | Endpoint | Permission | BQ Source | Component |
|---|---|---|---|---|
| DR-1 | `GET /api/v1/sales/daily` | `VIEW_SALES` | `alen_analytics_mart.vw_venta_diaria_b2b_b2c` | `DailySalesModule` |
| DR-2 | `GET /api/v1/sales/cross-sell` | `VIEW_CROSS_SELL_AI` | `vw_cross_sell_afinidad`, `vw_marketing_ai_recomendaciones` | `CrossSellMatrix` |
| DR-3 | `GET /api/v1/supply/inventory` | `VIEW_SUPPLY_ROUTES` | `vw_abastecimiento_inventario` | `SupplyAndRoutesView` |
| DR-3 | `GET /api/v1/logistics/routes` | `VIEW_SUPPLY_ROUTES` | `vw_desempeno_rutas` | `SupplyAndRoutesView` |
| DR-3 (E8) | `GET /api/v1/logistics/deliveries-map` | `VIEW_SUPPLY_ROUTES` | `vw_entregas_geo` (+ `cat_ciudades_geo`, `T001W`) | `DeliveriesMap` in `SupplyAndRoutesView` |
| DR-4 | `GET /api/v1/ai/demand-forecast` | `VIEW_FORECAST` | `vw_prediccion_demanda_2027` + `vw_venta_diaria_b2b_b2c` | `PredictiveAiStudio` |
| DR-4 | `GET /api/v1/ai/marketing-insights` | `VIEW_CROSS_SELL_AI` | `vw_marketing_ai_recomendaciones` | `PredictiveAiStudio` |
| DR-5 | `POST /api/v1/exports`, `GET /api/v1/exports/{job_id}` | `EXPORT_DATA` | requested view + `alen_app_security.export_jobs` | export button |
| — | `GET /api/v1/me` | valid session | `alen_app_security.usuarios`, `usuario_vkorg` | `AlEnDashboardShell` |
| — (E7) | — (frontend only) | — | — | `I18nProvider`, ES/EN selector in `AlEnDashboardShell` and `/login` |

## 4. Execution

```bash
# Data (Phase 0) — requires GCP_PROJECT_ID with BigQuery permissions
python scripts/bigquery/01_create_datasets_and_sap_data.py --dry-run        # statistics only, no GCP
python scripts/bigquery/01_create_datasets_and_sap_data.py
python scripts/bigquery/run_sql.py scripts/bigquery/02_analytics_mart_views.sql
python scripts/bigquery/run_sql.py scripts/ml/02_train_bqml_models.sql

# API (development: static tokens; copy config/dev/*.example.json to *.local.json)
APP_ENV=development AUTH_MODE=static STATIC_TOKENS_FILE=config/dev/tokens.local.json \
USER_DIRECTORY=file USERS_FILE=config/dev/users.local.json AUDIT_SINK=log \
GCP_PROJECT_ID=... EXPORT_BUCKET=... uvicorn --app-dir src api.main:app --reload
# Production: AUTH_MODE=google GOOGLE_OAUTH_AUDIENCE=... USER_DIRECTORY=bigquery AUDIT_SINK=bigquery

# Frontend
cd src/frontend && npm ci && npm run dev          # API_BASE_URL=http://127.0.0.1:8000
# Map (SPEC §12 E8): NEXT_PUBLIC_GOOGLE_MAPS_API_KEY in src/frontend/.env.local (Maps JavaScript API key
# restricted by referrer). Optional: NEXT_PUBLIC_GOOGLE_MAPS_MAP_ID (defaults to DEMO_MAP_ID, dev only).

# Tests
.venv/bin/python -m pytest                        # unit + security + api + data (without GCP)
GCP_PROJECT_ID=... .venv/bin/python -m pytest -m bigquery   # raw vs mart integrity (real BigQuery)
cd src/frontend && npm test && npm run typecheck
cd src/frontend && npm run build && PLAYWRIGHT_BROWSERS_PATH=/tmp/pw-browsers npm run e2e   # demo API + Next
```

`tests/e2e/demo_api.py` starts the real API (RBAC, tenant guard, schemas) with an in-memory runner
built from the synthetic generator. It is solely for e2e and visual review: forecasting and marketing
in this demo are approximations and do not originate from BQML.
