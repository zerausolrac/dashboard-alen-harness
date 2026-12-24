-- DR-5 · export of vw_venta_diaria_b2b_b2c
SELECT fecha, anio, mes, canal_distribucion, vkorg, marca, linea_negocio, unidad_medida, region, tipo_registro,
       venta_neta_mxn, volumen_total, margen_bruto_mxn, pedidos_unicos, ticket_promedio_mxn
FROM `alen_analytics_mart.vw_venta_diaria_b2b_b2c`
WHERE vkorg IN UNNEST(@vkorgs)
  AND (@start_date IS NULL OR fecha >= @start_date)
  AND (@end_date IS NULL OR fecha <= @end_date)
  AND (@canal IS NULL OR canal_distribucion = @canal)
  AND (@marca IS NULL OR marca = @marca)
  AND (@region IS NULL OR region = @region)
