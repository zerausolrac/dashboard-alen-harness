-- DR-4 · /api/v1/ai/marketing-insights · actionable customers (Churn + Next Best Brand)
SELECT
  kunnr, name1, vkorg, canal_distribucion, subcanal, region,
  dias_ultima_compra, frecuencia_trimestral, valor_monetario_trimestral_mxn, diversidad_marcas,
  churn_risk_score, riesgo, next_best_brand, propension_compra_cruzada, origen_recomendacion
FROM `alen_ml_models.vw_marketing_ai_recomendaciones`
WHERE vkorg IN UNNEST(@vkorgs)
  AND (@canal IS NULL OR canal_distribucion = @canal)
  AND (@riesgo IS NULL OR riesgo = @riesgo)
ORDER BY churn_risk_score DESC, valor_monetario_trimestral_mxn DESC
LIMIT @limit
