-- DR-3 · /api/v1/logistics/routes · route performance (SPEC §5.4)
-- Summable counters; weighted KPIs are computed in logistics_service.
SELECT
  ruta_id,
  canal,
  region,
  SUM(total_embarques)                          AS total_embarques,
  SUM(embarques_cerrados)                       AS embarques_cerrados,
  SUM(embarques_a_tiempo)                       AS embarques_a_tiempo,
  SUM(costo_total_flete_mxn)                    AS costo_total_flete_mxn,
  SUM(ocupacion_promedio_pct * total_embarques) AS ocupacion_ponderada,
  SUM(incidencias_count)                        AS incidencias_count
FROM `alen_analytics_mart.vw_desempeno_rutas`
WHERE vkorg IN UNNEST(@vkorgs)
  AND (@canal IS NULL OR canal = @canal)
  AND (@region IS NULL OR region = @region)
  AND (@mes IS NULL OR mes = @mes)
GROUP BY ruta_id, canal, region
ORDER BY ruta_id
