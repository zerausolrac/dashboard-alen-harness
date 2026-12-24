-- DR-3 (SPEC §12 E8) · /api/v1/logistics/deliveries-map · plant -> destination city deliveries
-- Summable counters; OTIF and average cost are computed in logistics_service.
SELECT
  werks_origen,
  nombre_centro,
  tipo_centro,
  latitud_origen,
  longitud_origen,
  ciudad,
  region_destino,
  pais,
  latitud_destino,
  longitud_destino,
  SUM(total_embarques)       AS total_embarques,
  SUM(embarques_cerrados)    AS embarques_cerrados,
  SUM(embarques_a_tiempo)    AS embarques_a_tiempo,
  SUM(en_ruta)               AS en_ruta,
  SUM(incidencias_count)     AS incidencias_count,
  SUM(costo_total_flete_mxn) AS costo_total_flete_mxn
FROM `alen_analytics_mart.vw_entregas_geo`
WHERE vkorg IN UNNEST(@vkorgs)
  AND (@canal IS NULL OR canal = @canal)
  AND (@region IS NULL OR region = @region)
  AND (@mes IS NULL OR mes = @mes)
GROUP BY werks_origen, nombre_centro, tipo_centro, latitud_origen, longitud_origen,
         ciudad, region_destino, pais, latitud_destino, longitud_destino
ORDER BY werks_origen, ciudad
