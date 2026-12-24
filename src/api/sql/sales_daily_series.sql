-- DR-1 · /api/v1/sales/daily · daily series (SPEC §5.1)
SELECT
  fecha,
  canal_distribucion,
  unidad_medida,
  tipo_registro,
  SUM(venta_neta_mxn)   AS venta_neta_mxn,
  SUM(volumen_total)    AS volumen_total,
  SUM(margen_bruto_mxn) AS margen_bruto_mxn
FROM `alen_analytics_mart.vw_venta_diaria_b2b_b2c`
WHERE vkorg IN UNNEST(@vkorgs)
  AND fecha BETWEEN @start_date AND @end_date
  AND (@canal IS NULL OR canal_distribucion = @canal)
  AND (@marca IS NULL OR marca = @marca)
  AND (@region IS NULL OR region = @region)
GROUP BY fecha, canal_distribucion, unidad_medida, tipo_registro
ORDER BY fecha, canal_distribucion
