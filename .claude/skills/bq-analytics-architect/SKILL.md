---
name: bq-analytics-architect
description: Deterministic architect for BigQuery, SAP data models (MARA, VBAK, VBAP, LIKP, MARD), B2B/B2C analytical views, and BigQuery ML for Grupo AlEn.
version: 1.0.0
---

# Skill: BigQuery & SAP Analytics Architect (Grupo AlEn)

## Execution Instructions
1. **Business Context:** Always consult `docs/business/grupo_alen_portfolio.md` and `docs/okf/sap_bigquery_ontology.yaml` before generating SQL.
2. **Target Datasets:**
   - `alen_sap_raw`: Mirror SAP tables partitioned by date (`2025-01-01` to `2027-12-31`).
   - `alen_analytics_mart`: Materialized/logical views (`vw_venta_diaria`, `vw_cross_sell`, `vw_abastecimiento`, `vw_rutas_distribucion`).
   - `alen_ml_models`: BQML models (`model_demanda_arima_2027`, `model_marketing_propension_b2b_b2c`).
3. **SQL Quality Rules:**
   - Use `PARTITION BY` and `CLUSTER BY` on all fact tables (`VBAK`, `VBAP`, `LIKP`).
   - Explicitly separate metrics for **Consumer Goods (B2C)** and **Industrial/Chemicals/Resins (B2B)**.
