-- DR-4 · /api/v1/ai/demand-forecast · actual historical volume
SELECT fecha, SUM(volumen_total) AS volumen_total
FROM `alen_analytics_mart.vw_venta_diaria_b2b_b2c`
WHERE vkorg IN UNNEST(@vkorgs)
  AND canal_distribucion = @canal
  AND tipo_registro = 'REAL'
  AND fecha <= @fecha_corte
  AND (@marca IS NULL OR marca = @marca)
GROUP BY fecha
ORDER BY fecha
