-- DR-4 · /api/v1/ai/marketing-insights · RFM / churn segments (SPEC §6.2)
SELECT
  riesgo,
  subcanal,
  canal_distribucion,
  COUNT(DISTINCT kunnr)               AS clientes,
  AVG(churn_risk_score)               AS churn_risk_promedio,
  SUM(valor_monetario_trimestral_mxn) AS valor_monetario_trimestral_mxn
FROM `alen_ml_models.vw_marketing_ai_recomendaciones`
WHERE vkorg IN UNNEST(@vkorgs)
  AND (@canal IS NULL OR canal_distribucion = @canal)
  AND (@riesgo IS NULL OR riesgo = @riesgo)
GROUP BY riesgo, subcanal, canal_distribucion
ORDER BY riesgo, subcanal
