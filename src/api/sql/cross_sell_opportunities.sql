-- DR-2 · /api/v1/sales/cross-sell · opportunities in active customers (<= 90 days without purchase)
SELECT
  kunnr, name1, vkorg, subcanal,
  next_best_brand, propension_compra_cruzada, origen_recomendacion, churn_risk_score
FROM `alen_ml_models.vw_marketing_ai_recomendaciones`
WHERE vkorg IN UNNEST(@vkorgs)
  AND canal_distribucion = @canal
  AND next_best_brand IS NOT NULL
  AND dias_ultima_compra <= 90
  AND (ARRAY_LENGTH(@marcas_destino) = 0 OR next_best_brand IN UNNEST(@marcas_destino))
ORDER BY propension_compra_cruzada DESC NULLS LAST, valor_monetario_trimestral_mxn DESC
LIMIT @limit
