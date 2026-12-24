-- DR-4 · /api/v1/ai/demand-forecast · ARIMA_PLUS forecast (SPEC §6.1)
SELECT
  fecha,
  SUM(forecast_value)                  AS forecast_value,
  SUM(prediction_interval_lower_bound) AS prediction_interval_lower_bound,
  SUM(prediction_interval_upper_bound) AS prediction_interval_upper_bound,
  COUNT(DISTINCT marca)                AS series
FROM `alen_ml_models.vw_prediccion_demanda_2027`
WHERE vkorg IN UNNEST(@vkorgs)
  AND canal_distribucion = @canal
  AND (@marca IS NULL OR marca = @marca)
  AND fecha > @fecha_corte
  AND fecha <= DATE_ADD(@fecha_corte, INTERVAL @horizonte_dias DAY)
GROUP BY fecha
ORDER BY fecha
