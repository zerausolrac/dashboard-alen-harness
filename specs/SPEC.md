# SPEC.md — AlEn Analytics Hub (Commercial, Logistics & Predictive SaaS)

> **INSTRUCTION FOR THE CODE AGENT:**
> This document is the Single Source of Truth (SSOT) for building the **AlEn Analytics Hub** web platform using a **Spec-Driven Development** architecture.
> **Strict Execution Rules:**
> 1. **Business Domain Fidelity:** All synthetic data, catalogs, and metrics must reflect the real brands of **Grupo AlEn** (B2C Consumer / Traditional Channel-Supermarkets and B2B Industrial Division).
> 2. **SAP Standard in BigQuery:** Base tables must adhere to SAP nomenclature and relationships (Material Master, Customers, Plants/Warehouses, Sales Orders, and Deliveries) for the years **2025, 2026, and 2027**.
> 3. **No Improvisation:** Do not invent metrics, roles, tables, or endpoints outside this contract. Every UI component must implement the mandatory states: `loading`, `empty`, `error`, and `unauthorized`.
> 4. **Security and Governance:** Business unit isolation (`VKORG` / `tenant_id`) and role-based access control (RBAC) are strictly enforced on the server before executing queries in BigQuery.

---

## 1. System Context and Scope

* **Project Name:** AlEn Analytics Hub
* **Application Type:** Enterprise Analytics Web App (BI + Supply Chain + Predictive AI) connected to Google BigQuery.
* **Brand Catalog and Business Lines (Grupo AlEn Domain):**
  * **Consumer Division (B2C / Retail / Traditional Channel / Supermarkets):**
    * *Cleaning and Disinfection:* **Cloralex** (El Rendidor, Mascotas, Sin Cloro), **Pinol** (Original, Aromas), **Flash**, **Sultán** (Muriatic Acid), **Cloraluz**, **Microdyn** (Food disinfectant).
    * *Fabric and Dish Care:* **Ensueño** (Fabric softeners), **Citrex** (Dish soap), **Blancatel** (Bleach, Powder detergent, Bar soap).
    * *Export Portfolio (USA / Central America):* **Pinalen**, **Cloralen**, **Lemi Shine**, **Xtra-Pine**.
  * **Industrial Division (B2B):**
    * *Chemical Products:* Sodium Hypochlorite, Hydrochloric Acid, Sodium Hydroxide, Anti-slip agent.
    * *Plastic and Natural Resins:* PET Flakes, HDPE/Polypropylene Pellets, Preforms, Caps, Pine Oil, Pine Pitch.
* **Target Users:** `Owner` (Executive Leadership), `Admin` (Commercial / Supply Chain Management), `Analyst` (Demand Planning / Marketing AI), `Viewer` (Account Executive / Logistics).
* **Quality Objectives:** Optimized analytical queries in BigQuery (partitioned by date and clustered by channel/brand), strict B2B vs. B2C separation, and predictive model traceability.

---

## 2. Product Goals

| ID | Product Goal | Dashboard Evidence | Success Criterion (KPI) |
| :--- | :--- | :--- | :--- |
| **PG-1** | Monitor daily B2B and B2C commercial performance. | KPI cards for net sales, volume (cases/tons), quota fulfillment (*Fill Rate*), and margin by brand (Cloralex, Pinol, Resins, etc.). | Leadership identifies daily sales deviations by channel and region in under 1 minute. |
| **PG-2** | Optimize supply chain, inventory, and distribution routes. | Map/table of inventory levels by plant, stockout alerts, and distribution route efficiency. | Supply Chain detects shortage risks by plant at least 7 days in advance. |
| **PG-3** | Drive revenue through Cross-Sell and Predictive AI. | Product affinity matrix (e.g., Cloralex + Pinol + Ensueño), B2B/B2C purchase propensity, and 90-day demand forecast. | Marketing and Planning execute targeted campaigns and adjust production without manual data wrangling. |

---

## 3. Dashboard Functional Requirements

| ID | Requirement | Authorized Roles | Acceptance Criteria | Failure Condition / Empty State |
| :--- | :--- | :--- | :--- | :--- |
| **DR-1** | **Daily Sales View (B2C and B2B):** KPI cards and time series for revenue and volume (2025–2027). | `Owner`, `Admin`, `Analyst`, `Viewer` | Toggle or compare channels (`B2C` vs `B2B`), Grupo AlEn brands, and date range (historical 2025–2026 and 2027 projection). | If the filter yields no sales, display *"No transactions recorded for this selection"* while preserving active filters. |
| **DR-2** | **Cross-Sell Analysis (Affinity):** Association rules and portfolio recommendations by customer. | `Admin`, `Analyst` | Shows frequently co-purchased product pairs/bundles (Support, Confidence, *Lift*) and cross-sell opportunities for active clients. | If a customer lacks sufficient history, display recommendations based on top performers in their segment (`B2C` or `B2B`). |
| **DR-3** | **Supply and Logistics Routes:** Plant/distribution center inventory status and delivery performance. | `Owner`, `Admin`, `Analyst` | Displays Days of Inventory on Hand (*DOH*) by plant/product, pending orders, and average transit time/cost per route. | If telemetry/delivery queries fail, render an alert banner and retry action without blocking other tabs. |
| **DR-4** | **Demand Forecasting and Marketing AI:** Volume predictions and intelligent customer segmentation. | `Owner`, `Admin`, `Analyst` | Visualizes actual vs. forecasted demand (including 2027 horizon) with confidence intervals and churn risk / *Next Best Offer* clusters. | If ML inference is unavailable for a new SKU, label it as *"Maturing SKU — ML forecast unavailable"*. |
| **DR-5** | **Export and Saved Reports:** Download filtered views in CSV format. | `Owner`, `Admin` | Exports dataset adhering to channel (`B2B`/`B2C`), sales organization, and RBAC permissions. | If the dataset exceeds 50,000 rows, enqueue an asynchronous BigQuery job and notify upon completion. |

---

## 4. BigQuery Data Architecture (Synthetic SAP Schema)

The code agent must provide a provisioning script (`setup_bigquery.sql` or Python script using `google-cloud-bigquery`) that creates the datasets and populates realistic synthetic data for **2025, 2026, and 2027**.

### 4.1 BigQuery Dataset Structure
1. `alen_sap_raw`: SAP-style master and transactional tables (partitioned by date).
2. `alen_analytics_mart`: Consolidated analytical views (Daily Sales, Cross-Sell, Supply, Routes).
3. `alen_ml_models`: **BigQuery ML** trained models and inference tables.
4. `alen_app_security`: User directory, roles, tenants (Sales Organizations), and audit trail.

### 4.2 Base SAP-Style Tables (`alen_sap_raw`)

```sql
-- 1. Material / Product Master (SAP: MARA / MAKT)
CREATE TABLE `alen_sap_raw.sap_mara_productos` (
  matnr STRING NOT NULL,          -- SAP Material Code (e.g., ALEN-CLX-001)
  maktx STRING NOT NULL,          -- Description (e.g., Cloralex El Rendidor 2L)
  marca STRING NOT NULL,          -- Cloralex, Pinol, Ensueño, Citrex, Flash, Sultán, Blancatel, Cloraluz, Microdyn, Químicos, Resinas
  linea_negocio STRING NOT NULL,  -- 'CONSUMO_B2C' | 'INDUSTRIAL_B2B'
  categoria STRING NOT NULL,      -- Bleach, Cleaners, Softeners, Dishwashing, PET Resins, Basic Chemicals
  unidad_medida STRING NOT NULL,  -- 'CJ' (Cases) for B2C | 'TON' (Metric Tons) for B2B
  precio_lista_mxn NUMERIC(12,2),
  costo_estandar_mxn NUMERIC(12,2)
);

-- 2. Plants and Distribution Centers (SAP: T001W)
CREATE TABLE `alen_sap_raw.sap_t001w_fabricas_cedis` (
  werks STRING NOT NULL,          -- SAP Plant/DC (e.g., PL01-STA-CATARINA, PL02-GUADALAJARA, PL03-TOLUCA, PL04-VILLAHERMOSA)
  nombre_centro STRING NOT NULL,
  tipo_centro STRING NOT NULL,    -- 'PLANTA_PRODUCCION' | 'CEDIS'
  region STRING NOT NULL,         -- Norte, Occidente, Centro, Sureste, Exportación
  capacidad_diaria_ton NUMERIC(12,2),
  latitud FLOAT64,
  longitud FLOAT64
);

-- 3. Customer Master (SAP: KNA1 / KNVV)
CREATE TABLE `alen_sap_raw.sap_kna1_clientes` (
  kunnr STRING NOT NULL,          -- SAP Customer ID
  name1 STRING NOT NULL,          -- Legal Name / Trade Name
  canal_distribucion STRING NOT NULL, -- 'B2C' (Retail, Wholesale, Traditional) | 'B2B' (Bottlers, Chemical Industry, Manufacturing)
  subcanal STRING NOT NULL,       -- 'Autoservicio', 'Canal Tradicional', 'E-Commerce', 'Industria Plástica', 'Tratamiento Aguas'
  region STRING NOT NULL,
  ciudad STRING NOT NULL,
  ruta_asignada STRING NOT NULL,  -- Assigned Logistics Route Code (e.g., RUT-NTE-01)
  limite_credito_mxn NUMERIC(14,2),
  fecha_alta DATE
);

-- 4. Inventory and Supply by Plant/DC (SAP: MARD)
CREATE TABLE `alen_sap_raw.sap_mard_abastecimiento` (
  fecha_corte DATE NOT NULL,
  werks STRING NOT NULL,          -- Plant / DC
  matnr STRING NOT NULL,          -- Material
  stock_libre_utilizacion NUMERIC(12,2),
  stock_en_transito NUMERIC(12,2),
  punto_reorden NUMERIC(12,2),
  lead_time_dias INT64
) PARTITION BY fecha_corte CLUSTER BY werks, matnr;

-- 5. Sales Order Headers and Items (SAP: VBAK / VBAP) - 2025, 2026, 2027 Data
CREATE TABLE `alen_sap_raw.sap_vbak_vbap_ventas` (
  vbeln STRING NOT NULL,          -- SAP Sales Document Number
  posnr STRING NOT NULL,          -- Item position
  erdat DATE NOT NULL,            -- Order creation date (2025-01-01 to 2027-12-31)
  vkorg STRING NOT NULL,          -- Sales Organization ('1000' Mexico B2C, '2000' Mexico B2B, '3000' Export)
  kunnr STRING NOT NULL,          -- Customer ID
  werks STRING NOT NULL,          -- Supplying Plant
  matnr STRING NOT NULL,          -- Material Code
  cantidad NUMERIC(12,2) NOT NULL,
  importe_neto_mxn NUMERIC(14,2) NOT NULL,
  descuento_mxn NUMERIC(12,2) DEFAULT 0,
  tipo_registro STRING NOT NULL   -- 'REAL' (2025 - Dec 2026) | 'SIMULADO_PLAN' (2027)
) PARTITION BY erdat CLUSTER BY vkorg, kunnr, matnr;

-- 6. Logistics Deliveries and Routes (SAP: LIKP / VTTK)
CREATE TABLE `alen_sap_raw.sap_likp_rutas_distribucion` (
  tknum STRING NOT NULL,          -- Shipment / Transportation Number
  vbeln STRING NOT NULL,          -- Associated Sales Order
  fecha_salida DATE NOT NULL,
  fecha_entrega_estimada DATE NOT NULL,
  fecha_entrega_real DATE,
  ruta_id STRING NOT NULL,        -- E.g., RUT-NTE-01, RUT-CTR-04, RUT-B2B-TANQUE-02
  werks_origen STRING NOT NULL,
  kunnr_destino STRING NOT NULL,
  canal STRING NOT NULL,          -- 'B2C' | 'B2B'
  estatus_entrega STRING NOT NULL,-- 'ENTREGADO_A_TIEMPO' | 'ENTREGADO_RETRASO' | 'EN_RUTA' | 'INCIDENCIA'
  costo_flete_mxn NUMERIC(12,2),
  ocupacion_vehiculo_pct NUMERIC(5,2)
) PARTITION BY fecha_salida CLUSTER BY canal, ruta_id;
```

### 4.3 Synthetic Data Generation Rules (2025–2027)
The data generator must include:
* **Realistic Seasonality:** Sales spikes for *Cloralex/Pinol* during rainy/deep-cleaning seasons (May–August) and year-end (November–December); steady demand with sustained growth for *PET Resins/B2B Chemicals*.
* **Cross-Sell Correlations:** Frequent shopping cart patterns for B2C (e.g., 65% of orders with *Cloralex* include *Pinol* or *Ensueño*; *Citrex* + *Microdyn* in retail) and B2B (*Sodium Hypochlorite* + *Hydrochloric Acid*).
* **Temporal Coverage:** Complete historical records from `2025-01-01` to `2026-12-16` (`REAL`) and operational/budget projections from `2026-12-17` to `2027-12-31` (`SIMULADO_PLAN`).

---

## 5. Analytical Views in BigQuery (`alen_analytics_mart`)

The agent must create these 4 SQL views in BigQuery to directly power the API:

1. **`vw_venta_diaria_b2b_b2c`**:
   * Aggregates `sap_vbak_vbap_ventas` joined with `sap_mara_productos` and `sap_kna1_clientes`.
   * Dimensions: `fecha`, `anio`, `mes`, `canal_distribucion` (`B2C` / `B2B`), `vkorg`, `marca`, `linea_negocio`, `region`.
   * Metrics: `venta_neta_mxn`, `volumen_total`, `margen_bruto_mxn`, `pedidos_unicos`, `ticket_promedio_mxn`.
2. **`vw_cross_sell_afinidad`**:
   * Market Basket Analysis grouping `vbeln` (orders) by `canal_distribucion`.
   * Computes pairs `(producto_a, producto_b)`, `frecuencia_conjunta`, `soporte_pct`, `confianza_pct`, and `lift` (filtering for `lift > 1.2`).
3. **`vw_abastecimiento_inventario`**:
   * Joins `sap_mard_abastecimiento` with the 30-day trailing average daily sales.
   * Calculates `dias_inventario_disponible (DOH)`, `estatus_abasto` (`CRITICO_QUIEBRE`, `BAJO_REORDEN`, `OPTIMO`, `SOBRESTOCK`), and `deficit_estimado`.
4. **`vw_desempeno_rutas`**:
   * Aggregates `sap_likp_rutas_distribucion` by `ruta_id`, `canal` (`B2C`/`B2B`), `werks_origen`, and `mes`.
   * Metrics: `total_embarques`, `otif_pct` (*On-Time In-Full*), `costo_promedio_flete`, `ocupacion_promedio_pct`, `incidencias_count`.

---

## 6. Predictive Models with BigQuery ML (`alen_ml_models`)

The agent must provide the SQL statements for **BigQuery ML (`CREATE OR REPLACE MODEL`)** and inference views (`ML.PREDICT` / `ML.FORECAST`):

1. **Demand Forecasting Model (`modelo_pronostico_demanda_arima`)**:
   * **Algorithm:** `ARIMA_PLUS` in BigQuery ML.
   * **Training:** Daily/weekly time series (`2025-01-01` to `2026-12-16`) segmented by `marca` and `canal_distribucion` (`B2C` vs `B2B`).
   * **Output (`vw_prediccion_demanda_2027`):** 180-day forecast (covering 2027) with `forecast_value`, `prediction_interval_lower_bound`, and `prediction_interval_upper_bound`.
2. **Marketing AI Model — Repurchase Propensity and Churn (`modelo_marketing_propension_xgb`)**:
   * **Algorithm:** `BOOSTED_TREE_CLASSIFIER` in BigQuery ML.
   * **Features:** Purchase recency (`dias_ultima_compra`), quarterly frequency, monetary value (RFM), `canal_distribucion`, `subcanal`, and purchased brand diversity.
   * **Output (`vw_marketing_ai_recomendaciones`):** Churn probability (`churn_risk_score`), cross-sell propensity, and *Next Best Brand* suggestions (e.g., recommend *Ensueño* to B2C clients who only buy *Cloralex*).

---

## 7. API Contract (Backend Endpoints)

Every request must validate session token, assigned sales organization (`vkorg`), and RBAC permissions before querying BigQuery.

| Endpoint | Method | Purpose | Key Parameters (*Query / Body*) | Expected Response (`200 OK`) |
| :--- | :--- | :--- | :--- | :--- |
| `/api/v1/sales/daily` | `GET` | Daily sales KPIs and time series (`DR-1`). | `canal` (`ALL\|B2C\|B2B`), `marca`, `start_date`, `end_date` | `{ kpis: { venta_total, volumen, margen_pct, yoy_growth }, series: [...] }` |
| `/api/v1/sales/cross-sell` | `GET` | Affinity matrix and recommendations (`DR-2`). | `canal` (`B2C\|B2B`), `marca_base`, `min_lift` | `{ pairs: [{ producto_a, producto_b, confianza, lift }], oportunidades: [...] }` |
| `/api/v1/supply/inventory` | `GET` | Inventory health by Plant/DC (`DR-3`). | `werks`, `estatus_abasto`, `linea_negocio` | `{ resumen_plantas: [...], alertas_quiebre: [...] }` |
| `/api/v1/logistics/routes` | `GET` | Logistics route performance metrics (`DR-3`). | `canal` (`B2C\|B2B`), `region`, `month` | `{ kpis_otif: {...}, rutas: [{ ruta_id, otif_pct, costo_flete, ocupacion }] }` |
| `/api/v1/ai/demand-forecast` | `GET` | ARIMA+ forecast 2025–2027 (`DR-4`). | `canal`, `marca`, `horizonte_dias` | `{ historico: [...], pronostico: [{ fecha, valor, min_ic, max_ic }] }` |
| `/api/v1/ai/marketing-insights` | `GET` | RFM segmentation, Churn & Next Best Offer (`DR-4`). | `canal`, `riesgo` (`ALTO\|MEDIO\|BAJO`) | `{ segmentos: [...], clientes_accionables: [...] }` |
| `/api/v1/exports` | `POST` | Export current view to CSV (`DR-5`). | `{ vista, filtros, formato: "CSV" }` | `{ job_id, status: "queued" \| "ready", download_url }` |

---

## 8. Frontend Component Architecture

The agent must construct a clean enterprise UI (corporate light theme inspired by Grupo AlEn's green/blue identity) with lateral navigation and persistent global filters:

| Component | Responsibility | Data / Props | Mandatory States | Behavioral Rules |
| :--- | :--- | :--- | :--- | :--- |
| **`AlEnDashboardShell`** | Shell layout, module navigation (Sales, Cross-Sell, Supply/Routes, Predictive AI), and Channel selector (`All`, `B2C Consumer`, `B2B Industrial`). | `currentUser`, `activeVkorg`, `route` | `loading`, `ready`, `unauthorized` | Block rendering until user session and permissions are verified. |
| **`GlobalFilterBar`** | Filters for Year (`2025`, `2026`, `2027`), Date Range, Brand (`Cloralex`, `Pinol`, `Ensueño`, etc.), and Region. | `filters`, `onFilterChange` | `ready`, `validating` | Synchronize all active widgets when parameters change. |
| **`DailySalesModule`** | KPI cards (Sales MXN, Cases/Tons, Margin) + B2C vs B2B comparison chart (`DR-1`). | `salesData` | `loading`, `success`, `empty`, `error` | Format currency in `MXN` and visually differentiate actual data (2025–2026) vs plan (2027). |
| **`CrossSellMatrix`** | Table/network of associated products with `Lift` and `Confidence` indicators (`DR-2`). | `crossSellData` | `loading`, `success`, `empty`, `error` | Highlight high-impact bundles (e.g., *Cloralex + Pinol*). |
| **`SupplyAndRoutesView`** | Inventory health indicators by Plant/DC (Santa Catarina, Guadalajara, Toluca, Villahermosa) and OTIF route performance table (`DR-3`). | `inventoryData`, `routesData` | `loading`, `success`, `empty`, `error` | Trigger red status alerts when `dias_inventario_disponible < lead_time_dias`. |
| **`PredictiveAiStudio`** | Demand forecast chart with confidence bands (2027) + priority client table for Marketing AI (`DR-4`). | `forecastData`, `marketingData` | `loading`, `success`, `empty`, `error` | Never render an empty forecast as zero (`0`). |

---

## 9. Role-Based Access Control (RBAC)

Mandatory server-side validation before executing BigQuery queries:

| Feature / Module | `Owner` | `Admin` | `Analyst` | `Viewer` |
| :--- | :---: | :---: | :---: | :---: |
| View Daily Sales (`B2C` and `B2B`) | Yes | Yes | Yes | Yes (Assigned `vkorg` only) |
| View Cross-Sell & Marketing AI | Yes | Yes | Yes | No |
| View Supply & Routes | Yes | Yes | Yes | Yes (Read-only) |
| Execute / View 2027 Demand Forecast | Yes | Yes | Yes | No |
| Export Datasets (`CSV`) | Yes | Yes | No | No |

---

## 10. Phased Implementation Plan for the Code Agent

To execute this project methodically, the code agent must strictly adhere to this sequence:

1. **Phase 1 — Data Infrastructure and Synthetic SAP Generator (`data_engineering/`):**
   * Create SQL/Python scripts to provision BigQuery datasets (`alen_sap_raw`, `alen_analytics_mart`, `alen_ml_models`).
   * Populate authentic Grupo AlEn product catalogs and coherent synthetic transactions for **2025, 2026, and 2027** (B2C and B2B).
   * Create the 4 analytical views and 2 BigQuery ML models (`ARIMA_PLUS` and `BOOSTED_TREE_CLASSIFIER`).
2. **Phase 2 — Backend API and Security Layer (`backend/`):**
   * Implement API server (Node.js/TypeScript or Python/FastAPI) using the official Google BigQuery client.
   * Implement RBAC middleware and mandatory sales organization (`vkorg`) filtering.
3. **Phase 3 — Frontend Web App (`frontend/`):**
   * Implement React/Next.js UI with Tailwind CSS and charting libraries (Recharts), handling all states (`loading`, `empty`, `error`, `unauthorized`).
4. **Phase 4 — Verification and Testing (`tests/`):**
   * Validate figure integrity between `alen_sap_raw` and `vw_venta_diaria_b2b_b2c`.
   * Verify that a `Viewer` cannot access `/api/v1/ai/marketing-insights` or export CSV files (`403 Forbidden`).

---

## 11. Approved Amendments (2026-12-16)

> Approved alongside `specs/ARCHITECTURE_PLAN.md`. Expands the contract without modifying previous sections.

| ID | Amendment | Rationale |
| :--- | :--- | :--- |
| **E1** | `GET /api/v1/me` → `{ email, rol, vkorgs_asignados: [...], permisos: [...] }`. Requires valid session. | `AlEnDashboardShell` (§8) requires `currentUser` and `activeVkorg` to gate rendering until permissions are verified. |
| **E2** | `GET /api/v1/exports/{job_id}` → `{ job_id, status: "queued" \| "running" \| "ready" \| "failed", download_url }`. Roles: `Owner`, `Admin`; creator only. | DR-5 mandates notifying users when an asynchronous export (>50,000 rows) is ready. |
| **E3** | Optional `vkorg` parameter across all read endpoints and in export `filtros`. Must belong to the user's assigned vkorgs, otherwise returns `403`. | Implements `activeVkorg` (§8) and mandatory sales organization filtering (§7, §9). |
| **E4** | Sales organization mapping: `1000` → Mexico `B2C`, `2000` → Mexico `B2B`, `3000` → Export `B2C` (Pinalen, Cloralen, Lemi Shine, Xtra-Pine). | Resolves `canal` ↔ `vkorg` deterministically on the server. |
| **E5** | `volumen` in `/sales/daily` is reported broken down by unit: `{ "CJ": n, "TON": n }`. | Cases (B2C) and Metric Tons (B2B) cannot be aggregated together. |
| **E6** | Mart views expose `vkorg` as a dimension (including `vw_cross_sell_afinidad`, `vw_abastecimiento_inventario`, and `vw_desempeno_rutas`), alongside auxiliary columns listed in the ontology. | Mandatory multi-tenant isolation on all queries. |

---

## 12. Approved Amendments (2026-12-17)

> Requested on 2026-12-17. Expands the contract without modifying previous sections.

| ID | Amendment | Rationale |
| :--- | :--- | :--- |
| **E7** | **Interface Language (Spanish / English).** `ES` / `EN` language selector in `AlEnDashboardShell` and `/login`. Spanish is default. Preference is stored in browser (`localStorage`) and updates `<html lang>`. Translates all UI text (navigation, filters, KPIs, tables, `loading`/`empty`/`error`/`unauthorized` states, status and region badges) and API error messages based on `error.code`. Date and number formatting follow selected locale (`es-MX` / `en-US`); currency remains `MXN`. Master data (plant, customer, material, brand, subchannel names) is not translated. API remains unchanged: query filter values (e.g., `region=Norte`) remain in Spanish. | Export users (vkorg `3000`) and executive leadership operate in English. |
| **E8** | **Deliveries Map (Google Maps) in "Supply and Routes"** (`DR-3`). `GET /api/v1/logistics/deliveries-map` → `{ plantas: [{ werks, nombre_centro, tipo_centro, latitud, longitud, total_embarques }], flujos: [{ werks_origen, ciudad, region_destino, pais, latitud, longitud, total_embarques, otif_pct, en_ruta, incidencias, costo_promedio_flete }], alcance }`. Parameters: `canal` (`B2C\|B2B`), `region` (origin plant region), `month` (`YYYY-MM`), `vkorg`. Permission `VIEW_SUPPLY_ROUTES` (same roles as §9 "View Supply & Routes"), mandatory filter by `vkorg`. Source: new view `alen_analytics_mart.vw_entregas_geo`, aggregating `sap_likp_rutas_distribucion` by month, origin plant, customer destination city (`sap_kna1_clientes.ciudad`), channel, and `vkorg`. Destination coordinates come from new catalog `alen_sap_raw.cat_ciudades_geo` (`ciudad`, `region`, `pais`, `latitud`, `longitud`; one row per `KNA1` city); origin coordinates from `T001W.latitud/longitud`. The `DeliveriesMap` component renders plants/DCs (color = inventory status from `/supply/inventory`), destination cities, and flow lines plant → city (stroke width = shipments, color = OTIF: ≥ 90% green, 80–90% amber, < 80% red). States: `loading`, `success`, `empty`, `error`, and "map unconfigured" if API key (`NEXT_PUBLIC_GOOGLE_MAPS_API_KEY`) is missing; a tabular fallback is provided in all cases. | Supply Chain requires visibility into delivery destinations and OTIF failures. The 20 cities in `KNA1` lacked coordinates: the catalog prevents inventing columns (CLAUDE.md §2). |
