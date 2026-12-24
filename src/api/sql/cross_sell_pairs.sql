-- DR-2 · /api/v1/sales/cross-sell · association rules (SPEC §5.2)
SELECT
  vkorg,
  producto_a, producto_a_desc, marca_a,
  producto_b, producto_b_desc, marca_b,
  frecuencia_conjunta, soporte_pct, confianza_pct, lift
FROM `alen_analytics_mart.vw_cross_sell_afinidad`
WHERE vkorg IN UNNEST(@vkorgs)
  AND canal_distribucion = @canal
  AND lift >= @min_lift
  AND (@marca_base IS NULL OR marca_a = @marca_base)
ORDER BY lift DESC, frecuencia_conjunta DESC
LIMIT @limit
