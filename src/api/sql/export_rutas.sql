-- DR-5 · export of vw_desempeno_rutas
SELECT mes, ruta_id, canal, werks_origen, region, vkorg, total_embarques, embarques_cerrados, embarques_a_tiempo,
       otif_pct, costo_promedio_flete, costo_total_flete_mxn, ocupacion_promedio_pct, incidencias_count
FROM `alen_analytics_mart.vw_desempeno_rutas`
WHERE vkorg IN UNNEST(@vkorgs)
  AND (@canal IS NULL OR canal = @canal)
  AND (@region IS NULL OR region = @region)
  AND (@mes IS NULL OR mes = @mes)
