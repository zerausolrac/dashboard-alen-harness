-- DR-3 · /api/v1/supply/inventory · latest inventory snapshot (SPEC §5.3)
SELECT
  fecha_corte, werks, nombre_centro, tipo_centro, region, vkorg, canal_distribucion,
  matnr, maktx, marca, linea_negocio, unidad_medida,
  stock_libre_utilizacion, stock_en_transito, punto_reorden, lead_time_dias,
  venta_diaria_promedio, dias_inventario_disponible, estatus_abasto, deficit_estimado
FROM `alen_analytics_mart.vw_abastecimiento_inventario`
WHERE vkorg IN UNNEST(@vkorgs)
  AND (@werks IS NULL OR werks = @werks)
  AND (@estatus_abasto IS NULL OR estatus_abasto = @estatus_abasto)
  AND (@linea_negocio IS NULL OR linea_negocio = @linea_negocio)
ORDER BY werks, estatus_abasto, matnr
