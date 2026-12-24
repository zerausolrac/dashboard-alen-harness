-- ==============================================================================
-- ANALYTICAL VIEWS (B2B / B2C) AND BIGQUERY ML PREDICTIVE MODELS - GRUPO ALEN
-- ==============================================================================

-- 1. Daily Sales View B2C and B2B
CREATE OR REPLACE VIEW `alen_analytics_mart.vw_venta_diaria` AS
SELECT
  s.erdat AS fecha,
  s.year AS anio,
  s.channel_type AS canal,
  s.brand AS marca,
  p.region,
  SUM(s.kwmeng) AS unidades_vendidas,
  SUM(s.netwr_mxn) AS venta_neta_mxn,
  SUM(s.margin_mxn) AS margen_bruto_mxn,
  SAFE_DIVIDE(SUM(s.margin_mxn), SUM(s.netwr_mxn)) AS margen_pct
FROM `alen_sap_raw.vbak_vbap` s
JOIN `alen_sap_raw.t001w` p ON s.werks = p.werks
GROUP BY 1, 2, 3, 4, 5;

-- 2. Cross-Sell View (Market Basket Analysis by B2C / B2B Channel)
CREATE OR REPLACE VIEW `alen_analytics_mart.vw_cross_sell` AS
WITH ordenes_totales AS (
  SELECT channel_type, COUNT(DISTINCT vbeln) AS total_ordenes
  FROM `alen_sap_raw.vbak_vbap`
  GROUP BY 1
),
pares AS (
  SELECT
    a.channel_type,
    a.brand AS marca_origen,
    b.brand AS marca_destino,
    COUNT(DISTINCT a.vbeln) AS ordenes_conjuntas
  FROM `alen_sap_raw.vbak_vbap` a
  JOIN `alen_sap_raw.vbak_vbap` b
    ON a.vbeln = b.vbeln AND a.brand < b.brand
  GROUP BY 1, 2, 3
)
SELECT
  p.channel_type AS canal,
  p.marca_origen,
  p.marca_destino,
  p.ordenes_conjuntas,
  ROUND(p.ordenes_conjuntas / o.total_ordenes, 4) AS soporte_pct
FROM pares p
JOIN ordenes_totales o ON p.channel_type = o.channel_type;

-- 3. Inventory Supply and Coverage View
CREATE OR REPLACE VIEW `alen_analytics_mart.vw_abastecimiento` AS
WITH demanda_30d AS (
  SELECT
    werks,
    matnr,
    SUM(kwmeng) / 30.0 AS demanda_diaria_prom
  FROM `alen_sap_raw.vbak_vbap`
  WHERE erdat BETWEEN DATE('2026-11-16') AND DATE('2026-12-16')
  GROUP BY 1, 2
)
SELECT
  m.werks AS planta,
  w.name1 AS nombre_planta,
  m.channel_type AS canal,
  m.brand AS marca,
  m.matnr,
  m.labst_unrestricted AS stock_disponible,
  m.eisbe_safety_stock AS stock_seguridad,
  ROUND(SAFE_DIVIDE(m.labst_unrestricted, NULLIF(d.demanda_diaria_prom, 0)), 1) AS dias_cobertura,
  CASE
    WHEN m.labst_unrestricted < m.eisbe_safety_stock THEN 'CRITICO_REABASTECER'
    WHEN m.labst_unrestricted < m.eisbe_safety_stock * 1.3 THEN 'ALERTA_PREVENTIVA'
    ELSE 'OPTIMO'
  END AS estatus_abasto
FROM `alen_sap_raw.mard` m
JOIN `alen_sap_raw.t001w` w ON m.werks = w.werks
LEFT JOIN demanda_30d d ON m.werks = d.werks AND m.matnr = d.matnr;

-- 4. Distribution Routes and OTIF View
CREATE OR REPLACE VIEW `alen_analytics_mart.vw_rutas_distribucion` AS
SELECT
  l.erdat AS fecha,
  l.channel_type AS canal,
  l.route_id AS ruta,
  w.region,
  COUNT(DISTINCT l.tknum) AS total_embarques,
  ROUND(AVG(CAST(l.delivered_on_time AS INT64)) * 100, 2) AS otif_pct,
  SUM(l.freight_cost_mxn) AS costo_flete_total_mxn
FROM `alen_sap_raw.likp_vttk` l
JOIN `alen_sap_raw.t001w` w ON l.werks = w.werks
GROUP BY 1, 2, 3, 4;

-- 5. BQML Predictive Model 1: Demand Forecast toward 2027 (ARIMA_PLUS)
CREATE OR REPLACE MODEL `alen_ml_models.model_demanda_arima_2027`
OPTIONS(
  model_type = 'ARIMA_PLUS',
  time_series_timestamp_col = 'fecha',
  time_series_data_col = 'unidades_vendidas',
  time_series_id_col = ['canal', 'marca'],
  horizon = 365,
  auto_arima = TRUE
) AS
SELECT
  fecha,
  canal,
  marca,
  SUM(unidades_vendidas) AS unidades_vendidas
FROM `alen_analytics_mart.vw_venta_diaria`
WHERE fecha <= DATE('2026-12-31')
GROUP BY 1, 2, 3;

-- 6. BQML Predictive Model 2: Marketing AI - Purchase Propensity / Next Best Brand
CREATE OR REPLACE MODEL `alen_ml_models.model_marketing_propension_ai`
OPTIONS(
  model_type = 'BOOSTED_TREE_CLASSIFIER',
  input_label_cols = ['recompra_30d'],
  max_iterations = 30
) AS
WITH cliente_features AS (
  SELECT
    k.kunnr,
    k.channel_type,
    k.segment,
    k.region,
    COUNT(DISTINCT s.vbeln) AS frecuencia_pedidos,
    AVG(s.netwr_mxn) AS ticket_promedio_mxn,
    COUNT(DISTINCT s.brand) AS diversidad_marcas,
    IF(COUNT(DISTINCT s.vbeln) > 15, 1, 0) AS recompra_30d
  FROM `alen_sap_raw.kna1` k
  JOIN `alen_sap_raw.vbak_vbap` s ON k.kunnr = s.kunnr
  WHERE s.year IN (2025, 2026)
  GROUP BY 1, 2, 3, 4
)
SELECT
  channel_type,
  segment,
  region,
  frecuencia_pedidos,
  ticket_promedio_mxn,
  diversidad_marcas,
  recompra_30d
FROM cliente_features;
