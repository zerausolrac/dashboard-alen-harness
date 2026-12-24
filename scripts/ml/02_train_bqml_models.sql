-- ==============================================================================
-- alen_ml_models — BigQuery ML models and inference views (SPEC §6)
-- Requires: scripts/bigquery/02_analytics_mart_views.sql already executed.
-- Execute: python scripts/bigquery/run_sql.py scripts/ml/02_train_bqml_models.sql
-- ==============================================================================

-- 1. Demand forecasting (ARIMA_PLUS) -------------------------------------------
-- Trains only on REAL data (2025-01-01 → 2026-12-16), ensuring the 2027 plan
-- does not contaminate training. Series: vkorg × canal × marca (single unit per series).
-- 380-day horizon: 2026-12-17 → 2027-12-31.
CREATE OR REPLACE MODEL `alen_ml_models.modelo_pronostico_demanda_arima`
OPTIONS (
  model_type                = 'ARIMA_PLUS',
  time_series_timestamp_col = 'fecha',
  time_series_data_col      = 'volumen_total',
  time_series_id_col        = ['vkorg', 'canal_distribucion', 'marca'],
  data_frequency            = 'DAILY',
  horizon                   = 380,
  auto_arima                = TRUE,
  holiday_region            = 'MX',
  clean_spikes_and_dips     = TRUE
) AS
SELECT fecha, vkorg, canal_distribucion, marca, SUM(volumen_total) AS volumen_total
FROM `alen_analytics_mart.vw_venta_diaria_b2b_b2c`
WHERE tipo_registro = 'REAL'
  AND fecha BETWEEN DATE '2025-01-01' AND DATE '2026-12-16'
GROUP BY fecha, vkorg, canal_distribucion, marca;

CREATE OR REPLACE VIEW `alen_ml_models.vw_prediccion_demanda_2027` AS
SELECT
  vkorg,
  canal_distribucion,
  marca,
  DATE(forecast_timestamp)          AS fecha,
  forecast_value,
  prediction_interval_lower_bound,
  prediction_interval_upper_bound,
  confidence_level
FROM ML.FORECAST(MODEL `alen_ml_models.modelo_pronostico_demanda_arima`,
                 STRUCT(380 AS horizon, 0.9 AS confidence_level));

-- 2. RFM Features per customer and snapshot date -------------------------------
-- Monthly snapshots (training) + operational snapshot 2026-12-16 (inference).
-- Historical window: 365 days prior to snapshot, REAL data only.
CREATE OR REPLACE VIEW `alen_ml_models.vw_features_cliente` AS
WITH cortes AS (
  SELECT fecha_corte
  FROM UNNEST(ARRAY_CONCAT(
         GENERATE_DATE_ARRAY(DATE '2025-04-01', DATE '2026-09-01', INTERVAL 1 MONTH),
         [DATE '2026-12-16'])) AS fecha_corte
),
historia AS (
  SELECT k.fecha_corte, v.kunnr, v.vkorg, v.erdat, v.vbeln, v.importe_neto_mxn, p.marca
  FROM cortes AS k
  JOIN `alen_sap_raw.sap_vbak_vbap_ventas` AS v
    ON v.erdat <= k.fecha_corte AND v.erdat > DATE_SUB(k.fecha_corte, INTERVAL 365 DAY)
  JOIN `alen_sap_raw.sap_mara_productos` AS p USING (matnr)
  WHERE v.tipo_registro = 'REAL'
)
SELECT
  h.fecha_corte,
  h.kunnr,
  ANY_VALUE(h.vkorg)                                      AS vkorg,
  c.canal_distribucion,
  c.subcanal,
  c.region,
  DATE_DIFF(h.fecha_corte, MAX(h.erdat), DAY)              AS dias_ultima_compra,
  COUNT(DISTINCT IF(h.erdat > DATE_SUB(h.fecha_corte, INTERVAL 90 DAY), h.vbeln, NULL)) AS frecuencia_trimestral,
  SUM(IF(h.erdat > DATE_SUB(h.fecha_corte, INTERVAL 90 DAY), h.importe_neto_mxn, 0))    AS valor_monetario_trimestral_mxn,
  COUNT(DISTINCT h.marca)                                  AS diversidad_marcas
FROM historia AS h
JOIN `alen_sap_raw.sap_kna1_clientes` AS c USING (kunnr)
GROUP BY h.fecha_corte, h.kunnr, c.canal_distribucion, c.subcanal, c.region;

-- 3. Marketing AI — repurchase propensity / churn (BOOSTED_TREE_CLASSIFIER) ----
-- Label is leakage-free: recompra_90d = was there an order in the 90 days
-- AFTER the snapshot date? Features use only information prior to snapshot date.
CREATE OR REPLACE MODEL `alen_ml_models.modelo_marketing_propension_xgb`
OPTIONS (
  model_type               = 'BOOSTED_TREE_CLASSIFIER',
  input_label_cols         = ['recompra_90d'],
  max_iterations           = 50,
  data_split_method        = 'RANDOM',
  data_split_eval_fraction = 0.2,
  enable_global_explain    = TRUE
) AS
WITH etiquetas AS (
  SELECT f.fecha_corte, f.kunnr,
         LOGICAL_OR(v.vbeln IS NOT NULL) AS recompra_90d
  FROM `alen_ml_models.vw_features_cliente` AS f
  LEFT JOIN `alen_sap_raw.sap_vbak_vbap_ventas` AS v
    ON v.kunnr = f.kunnr
   AND v.tipo_registro = 'REAL'
   AND v.erdat >  f.fecha_corte
   AND v.erdat <= DATE_ADD(f.fecha_corte, INTERVAL 90 DAY)
  WHERE f.fecha_corte <= DATE '2026-09-01'
  GROUP BY f.fecha_corte, f.kunnr
)
SELECT
  f.canal_distribucion,
  f.subcanal,
  f.dias_ultima_compra,
  f.frecuencia_trimestral,
  f.valor_monetario_trimestral_mxn,
  f.diversidad_marcas,
  e.recompra_90d
FROM `alen_ml_models.vw_features_cliente` AS f
JOIN etiquetas AS e USING (fecha_corte, kunnr);

-- 4. Marketing AI Recommendations (Churn + Next Best Brand) -------------------
-- next_best_brand: unpurchased brand with highest lift from a brand the
--   customer already buys (vw_cross_sell_afinidad). If no rule exists (insufficient
--   history), uses top-selling brand in their segment (vkorg × subcanal)
--   that they do not buy; in that case origen_recomendacion = 'TOP_SEGMENTO'.
-- propension_compra_cruzada = confidence P(B|A) of selected rule (NULL if from segment top).
CREATE OR REPLACE VIEW `alen_ml_models.vw_marketing_ai_recomendaciones` AS
WITH prediccion AS (
  SELECT
    kunnr, vkorg, canal_distribucion, subcanal, region,
    dias_ultima_compra, frecuencia_trimestral, valor_monetario_trimestral_mxn, diversidad_marcas,
    (SELECT pr.prob FROM UNNEST(predicted_recompra_90d_probs) AS pr WHERE pr.label = TRUE) AS prob_recompra
  FROM ML.PREDICT(MODEL `alen_ml_models.modelo_marketing_propension_xgb`,
                  (SELECT * FROM `alen_ml_models.vw_features_cliente` WHERE fecha_corte = DATE '2026-12-16'))
),
marcas_cliente AS (
  SELECT DISTINCT v.kunnr, p.marca
  FROM `alen_sap_raw.sap_vbak_vbap_ventas` AS v
  JOIN `alen_sap_raw.sap_mara_productos` AS p USING (matnr)
  WHERE v.tipo_registro = 'REAL'
),
afinidad_marca AS (
  SELECT vkorg, marca_a, marca_b, MAX(lift) AS lift, MAX(confianza_pct) AS confianza_pct
  FROM `alen_analytics_mart.vw_cross_sell_afinidad`
  WHERE marca_a != marca_b
  GROUP BY vkorg, marca_a, marca_b
),
candidatas_afinidad AS (
  SELECT mc.kunnr, a.marca_b AS marca, MAX(a.lift) AS lift, MAX(a.confianza_pct) AS confianza_pct
  FROM marcas_cliente AS mc
  JOIN prediccion AS pr USING (kunnr)
  JOIN afinidad_marca AS a ON a.vkorg = pr.vkorg AND a.marca_a = mc.marca
  LEFT JOIN marcas_cliente AS ya ON ya.kunnr = mc.kunnr AND ya.marca = a.marca_b
  WHERE ya.kunnr IS NULL
  GROUP BY mc.kunnr, a.marca_b
),
mejor_afinidad AS (
  SELECT * FROM candidatas_afinidad
  QUALIFY ROW_NUMBER() OVER (PARTITION BY kunnr ORDER BY lift DESC, confianza_pct DESC, marca) = 1
),
venta_segmento AS (
  SELECT v.vkorg, c.subcanal, p.marca, SUM(v.importe_neto_mxn) AS venta
  FROM `alen_sap_raw.sap_vbak_vbap_ventas` AS v
  JOIN `alen_sap_raw.sap_kna1_clientes` AS c USING (kunnr)
  JOIN `alen_sap_raw.sap_mara_productos` AS p USING (matnr)
  WHERE v.tipo_registro = 'REAL'
  GROUP BY v.vkorg, c.subcanal, p.marca
),
top_segmento AS (
  SELECT pr.kunnr, vs.marca
  FROM prediccion AS pr
  JOIN venta_segmento AS vs ON vs.vkorg = pr.vkorg AND vs.subcanal = pr.subcanal
  LEFT JOIN marcas_cliente AS ya ON ya.kunnr = pr.kunnr AND ya.marca = vs.marca
  WHERE ya.kunnr IS NULL
  QUALIFY ROW_NUMBER() OVER (PARTITION BY pr.kunnr ORDER BY vs.venta DESC, vs.marca) = 1
)
SELECT
  pr.kunnr,
  c.name1,
  pr.vkorg,
  pr.canal_distribucion,
  pr.subcanal,
  pr.region,
  pr.dias_ultima_compra,
  pr.frecuencia_trimestral,
  pr.valor_monetario_trimestral_mxn,
  pr.diversidad_marcas,
  ROUND(pr.prob_recompra, 4)       AS prob_recompra,
  ROUND(1 - pr.prob_recompra, 4)   AS churn_risk_score,
  CASE
    WHEN 1 - pr.prob_recompra >= 0.6 THEN 'ALTO'
    WHEN 1 - pr.prob_recompra >= 0.3 THEN 'MEDIO'
    ELSE 'BAJO'
  END AS riesgo,
  COALESCE(ma.marca, ts.marca)     AS next_best_brand,
  ROUND(ma.confianza_pct / 100, 4) AS propension_compra_cruzada,
  CASE
    WHEN ma.marca IS NOT NULL THEN 'AFINIDAD'
    WHEN ts.marca IS NOT NULL THEN 'TOP_SEGMENTO'
    ELSE 'SIN_RECOMENDACION'
  END AS origen_recomendacion
FROM prediccion AS pr
JOIN `alen_sap_raw.sap_kna1_clientes` AS c USING (kunnr)
LEFT JOIN mejor_afinidad AS ma USING (kunnr)
LEFT JOIN top_segmento   AS ts USING (kunnr);
