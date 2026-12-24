-- DR-5 · export of vw_cross_sell_afinidad
SELECT vkorg, canal_distribucion, producto_a, producto_a_desc, marca_a, producto_b, producto_b_desc, marca_b,
       frecuencia_conjunta, soporte_pct, confianza_pct, lift
FROM `alen_analytics_mart.vw_cross_sell_afinidad`
WHERE vkorg IN UNNEST(@vkorgs)
  AND (@canal IS NULL OR canal_distribucion = @canal)
  AND (@marca IS NULL OR marca_a = @marca)
