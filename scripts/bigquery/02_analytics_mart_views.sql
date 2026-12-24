-- ==============================================================================
-- alen_analytics_mart — Analytical views (SPEC §5, amendment §11 E6)
-- Authorized columns: docs/okf/sap_bigquery_ontology.yaml (VW_*)
-- Execute: python scripts/bigquery/run_sql.py scripts/bigquery/02_analytics_mart_views.sql
-- Every view exposes `vkorg` for mandatory multi-tenant API filtering.
-- ==============================================================================

-- 1. Daily Sales B2C / B2B -----------------------------------------------------
-- Region is derived from customer (KNA1). Unit (CJ/TON) is a dimension because
-- volume units cannot be summed across different units.
CREATE OR REPLACE VIEW `alen_analytics_mart.vw_venta_diaria_b2b_b2c` AS
SELECT
  v.erdat                                   AS fecha,
  EXTRACT(YEAR FROM v.erdat)                AS anio,
  EXTRACT(MONTH FROM v.erdat)               AS mes,
  c.canal_distribucion,
  v.vkorg,
  p.marca,
  p.linea_negocio,
  p.unidad_medida,
  c.region,
  v.tipo_registro,
  SUM(v.importe_neto_mxn)                                        AS venta_neta_mxn,
  SUM(v.cantidad)                                                AS volumen_total,
  SUM(v.importe_neto_mxn - v.cantidad * p.costo_estandar_mxn)    AS margen_bruto_mxn,
  COUNT(DISTINCT v.vbeln)                                        AS pedidos_unicos,
  SAFE_DIVIDE(SUM(v.importe_neto_mxn), COUNT(DISTINCT v.vbeln))  AS ticket_promedio_mxn
FROM `alen_sap_raw.sap_vbak_vbap_ventas` AS v
JOIN `alen_sap_raw.sap_mara_productos`   AS p USING (matnr)
JOIN `alen_sap_raw.sap_kna1_clientes`    AS c USING (kunnr)
GROUP BY fecha, anio, mes, c.canal_distribucion, v.vkorg, p.marca, p.linea_negocio,
         p.unidad_medida, c.region, v.tipo_registro;

-- 2. Cross-Sell / Market Basket Analysis ---------------------------------------
-- Directed association rules A → B by (vkorg, canal). REAL orders only and lift > 1.2.
CREATE OR REPLACE VIEW `alen_analytics_mart.vw_cross_sell_afinidad` AS
WITH lineas AS (
  SELECT DISTINCT v.vkorg, c.canal_distribucion, v.vbeln, v.matnr
  FROM `alen_sap_raw.sap_vbak_vbap_ventas` AS v
  JOIN `alen_sap_raw.sap_kna1_clientes`    AS c USING (kunnr)
  WHERE v.tipo_registro = 'REAL'
),
totales AS (
  SELECT vkorg, canal_distribucion, COUNT(DISTINCT vbeln) AS total_pedidos
  FROM lineas GROUP BY vkorg, canal_distribucion
),
por_producto AS (
  SELECT vkorg, canal_distribucion, matnr, COUNT(DISTINCT vbeln) AS pedidos_producto
  FROM lineas GROUP BY vkorg, canal_distribucion, matnr
),
pares AS (
  SELECT a.vkorg, a.canal_distribucion, a.matnr AS producto_a, b.matnr AS producto_b,
         COUNT(*) AS frecuencia_conjunta
  FROM lineas AS a
  JOIN lineas AS b
    ON a.vbeln = b.vbeln AND a.vkorg = b.vkorg
   AND a.canal_distribucion = b.canal_distribucion AND a.matnr != b.matnr
  GROUP BY a.vkorg, a.canal_distribucion, producto_a, producto_b
),
metricas AS (
  SELECT
    pr.vkorg, pr.canal_distribucion,
    pr.producto_a, ma.maktx AS producto_a_desc, ma.marca AS marca_a,
    pr.producto_b, mb.maktx AS producto_b_desc, mb.marca AS marca_b,
    pr.frecuencia_conjunta,
    ROUND(100 * pr.frecuencia_conjunta / t.total_pedidos, 4)       AS soporte_pct,
    ROUND(100 * pr.frecuencia_conjunta / pa.pedidos_producto, 4)   AS confianza_pct,
    ROUND(SAFE_DIVIDE(pr.frecuencia_conjunta * t.total_pedidos,
                      pa.pedidos_producto * pb.pedidos_producto), 4) AS lift
  FROM pares AS pr
  JOIN totales      AS t  USING (vkorg, canal_distribucion)
  JOIN por_producto AS pa ON pa.vkorg = pr.vkorg AND pa.canal_distribucion = pr.canal_distribucion AND pa.matnr = pr.producto_a
  JOIN por_producto AS pb ON pb.vkorg = pr.vkorg AND pb.canal_distribucion = pr.canal_distribucion AND pb.matnr = pr.producto_b
  JOIN `alen_sap_raw.sap_mara_productos` AS ma ON ma.matnr = pr.producto_a
  JOIN `alen_sap_raw.sap_mara_productos` AS mb ON mb.matnr = pr.producto_b
)
SELECT * FROM metricas WHERE lift > 1.2;

-- 3. Supply and inventory (latest MARD snapshot) -------------------------------
-- DOH = available stock / average daily sales over the 30 days prior to snapshot.
-- deficit_estimado covers lead time + 7 days (PG-2: ≥ 7 days advance warning).
-- vkorg derived from the sales org under which the material is sold (ARCHITECTURE_PLAN A6).
CREATE OR REPLACE VIEW `alen_analytics_mart.vw_abastecimiento_inventario` AS
WITH corte AS (
  SELECT MAX(fecha_corte) AS fecha_corte FROM `alen_sap_raw.sap_mard_abastecimiento`
),
demanda_30d AS (
  SELECT v.werks, v.matnr, SUM(v.cantidad) / 30 AS venta_diaria_promedio
  FROM `alen_sap_raw.sap_vbak_vbap_ventas` AS v
  CROSS JOIN corte
  WHERE v.tipo_registro = 'REAL'
    AND v.erdat BETWEEN DATE_SUB(corte.fecha_corte, INTERVAL 29 DAY) AND corte.fecha_corte
  GROUP BY v.werks, v.matnr
),
material_vkorg AS (
  SELECT DISTINCT matnr, vkorg FROM `alen_sap_raw.sap_vbak_vbap_ventas`
),
base AS (
  SELECT
    m.fecha_corte, m.werks, w.nombre_centro, w.tipo_centro, w.region,
    mv.vkorg,
    IF(p.linea_negocio = 'INDUSTRIAL_B2B', 'B2B', 'B2C') AS canal_distribucion,
    m.matnr, p.maktx, p.marca, p.linea_negocio, p.unidad_medida,
    m.stock_libre_utilizacion, m.stock_en_transito, m.punto_reorden, m.lead_time_dias,
    ROUND(COALESCE(d.venta_diaria_promedio, 0), 2) AS venta_diaria_promedio,
    ROUND(SAFE_DIVIDE(m.stock_libre_utilizacion, d.venta_diaria_promedio), 1) AS dias_inventario_disponible
  FROM `alen_sap_raw.sap_mard_abastecimiento` AS m
  JOIN corte USING (fecha_corte)
  JOIN `alen_sap_raw.sap_t001w_fabricas_cedis` AS w USING (werks)
  JOIN `alen_sap_raw.sap_mara_productos`       AS p USING (matnr)
  JOIN material_vkorg                          AS mv USING (matnr)
  LEFT JOIN demanda_30d                        AS d USING (werks, matnr)
)
SELECT
  base.*,
  CASE
    WHEN stock_libre_utilizacion <= 0 OR dias_inventario_disponible < lead_time_dias THEN 'CRITICO_QUIEBRE'
    WHEN stock_libre_utilizacion <= punto_reorden THEN 'BAJO_REORDEN'
    WHEN dias_inventario_disponible IS NULL OR dias_inventario_disponible > 60 THEN 'SOBRESTOCK'
    ELSE 'OPTIMO'
  END AS estatus_abasto,
  ROUND(GREATEST(0, venta_diaria_promedio * (lead_time_dias + 7)
                    - (stock_libre_utilizacion + stock_en_transito)), 2) AS deficit_estimado
FROM base;

-- 4. Route Performance ---------------------------------------------------------
-- Includes auxiliary counters (embarques_cerrados, embarques_a_tiempo,
-- costo_total_flete_mxn) to re-aggregate weighted KPIs in the API.
CREATE OR REPLACE VIEW `alen_analytics_mart.vw_desempeno_rutas` AS
WITH pedido_vkorg AS (
  SELECT DISTINCT vbeln, vkorg FROM `alen_sap_raw.sap_vbak_vbap_ventas`
)
SELECT
  DATE_TRUNC(r.fecha_salida, MONTH) AS mes,
  r.ruta_id,
  r.canal,
  r.werks_origen,
  w.region,
  pv.vkorg,
  COUNT(DISTINCT r.tknum) AS total_embarques,
  COUNTIF(r.estatus_entrega IN ('ENTREGADO_A_TIEMPO', 'ENTREGADO_RETRASO', 'INCIDENCIA')) AS embarques_cerrados,
  COUNTIF(r.estatus_entrega = 'ENTREGADO_A_TIEMPO') AS embarques_a_tiempo,
  ROUND(100 * SAFE_DIVIDE(
      COUNTIF(r.estatus_entrega = 'ENTREGADO_A_TIEMPO'),
      COUNTIF(r.estatus_entrega IN ('ENTREGADO_A_TIEMPO', 'ENTREGADO_RETRASO', 'INCIDENCIA'))), 2) AS otif_pct,
  ROUND(AVG(r.costo_flete_mxn), 2)        AS costo_promedio_flete,
  SUM(r.costo_flete_mxn)                  AS costo_total_flete_mxn,
  ROUND(AVG(r.ocupacion_vehiculo_pct), 2) AS ocupacion_promedio_pct,
  COUNTIF(r.estatus_entrega = 'INCIDENCIA') AS incidencias_count
FROM `alen_sap_raw.sap_likp_rutas_distribucion` AS r
JOIN `alen_sap_raw.sap_t001w_fabricas_cedis`    AS w ON w.werks = r.werks_origen
JOIN pedido_vkorg                               AS pv ON pv.vbeln = r.vbeln
GROUP BY mes, r.ruta_id, r.canal, r.werks_origen, w.region, pv.vkorg;

-- 5. Geolocated Deliveries (SPEC §12 E8) ---------------------------------------
-- Origin plant (T001W) → customer destination city (KNA1.ciudad + cat_ciudades_geo).
-- `region` is the origin plant region, matching vw_desempeno_rutas.
CREATE OR REPLACE VIEW `alen_analytics_mart.vw_entregas_geo` AS
WITH pedido_vkorg AS (
  SELECT DISTINCT vbeln, vkorg FROM `alen_sap_raw.sap_vbak_vbap_ventas`
)
SELECT
  DATE_TRUNC(r.fecha_salida, MONTH) AS mes,
  r.werks_origen,
  w.nombre_centro,
  w.tipo_centro,
  w.region,
  w.latitud  AS latitud_origen,
  w.longitud AS longitud_origen,
  k.ciudad,
  g.region   AS region_destino,
  g.pais,
  g.latitud  AS latitud_destino,
  g.longitud AS longitud_destino,
  r.canal,
  pv.vkorg,
  COUNT(DISTINCT r.tknum) AS total_embarques,
  COUNTIF(r.estatus_entrega IN ('ENTREGADO_A_TIEMPO', 'ENTREGADO_RETRASO', 'INCIDENCIA')) AS embarques_cerrados,
  COUNTIF(r.estatus_entrega = 'ENTREGADO_A_TIEMPO') AS embarques_a_tiempo,
  COUNTIF(r.estatus_entrega = 'EN_RUTA')            AS en_ruta,
  COUNTIF(r.estatus_entrega = 'INCIDENCIA')         AS incidencias_count,
  SUM(r.costo_flete_mxn)                            AS costo_total_flete_mxn
FROM `alen_sap_raw.sap_likp_rutas_distribucion` AS r
JOIN `alen_sap_raw.sap_t001w_fabricas_cedis`    AS w  ON w.werks = r.werks_origen
JOIN `alen_sap_raw.sap_kna1_clientes`           AS k  ON k.kunnr = r.kunnr_destino
JOIN `alen_sap_raw.cat_ciudades_geo`            AS g  ON g.ciudad = k.ciudad
JOIN pedido_vkorg                               AS pv ON pv.vbeln = r.vbeln
GROUP BY mes, r.werks_origen, w.nombre_centro, w.tipo_centro, w.region, w.latitud, w.longitud,
         k.ciudad, g.region, g.pais, g.latitud, g.longitud, r.canal, pv.vkorg;
