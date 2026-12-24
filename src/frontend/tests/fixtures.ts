import type { CrossSell, DailySales, DemandForecast, Inventory, MarketingInsights, Me, Routes } from "@/lib/api/types";

export const sales: DailySales = {
  kpis: { venta_total: 5000, volumen: { CJ: 22, TON: 2.5 }, margen_pct: 32, yoy_growth: 12.5 },
  series: [
    { fecha: "2026-12-15", canal_distribucion: "B2C", unidad_medida: "CJ", tipo_registro: "REAL", venta_neta_mxn: 1000, volumen_total: 10, margen_bruto_mxn: 400 },
    { fecha: "2026-12-15", canal_distribucion: "B2B", unidad_medida: "TON", tipo_registro: "REAL", venta_neta_mxn: 3000, volumen_total: 2.5, margen_bruto_mxn: 900 },
    { fecha: "2026-12-20", canal_distribucion: "B2C", unidad_medida: "CJ", tipo_registro: "SIMULADO_PLAN", venta_neta_mxn: 1000, volumen_total: 12, margen_bruto_mxn: 300 },
  ],
  alcance: { vkorgs: ["1000", "2000"] },
};

export const crossSell: CrossSell = {
  pairs: [
    { vkorg: "1000", producto_a: "ALEN-CLX-001", producto_a_desc: "Cloralex El Rendidor 2L", marca_a: "Cloralex", producto_b: "ALEN-PIN-002", producto_b_desc: "Pinol Aromas 1L", marca_b: "Pinol", frecuencia: 695, soporte: 4.8, confianza: 21.3, lift: 1.46 },
    { vkorg: "1000", producto_a: "ALEN-FLA-001", producto_a_desc: "Flash 1L", marca_a: "Flash", producto_b: "ALEN-SUL-001", producto_b_desc: "Sultán 1L", marca_b: "Sultán", frecuencia: 40, soporte: 0.3, confianza: 9.1, lift: 1.25 },
  ],
  oportunidades: [],
  fallback: null,
  mensaje: null,
  alcance: { vkorgs: ["1000"] },
};

export const inventory: Inventory = {
  fecha_corte: "2026-12-16",
  resumen_plantas: [{ werks: "PL01-STA-CATARINA", nombre_centro: "Planta Santa Catarina (Matriz)", tipo_centro: "PLANTA_PRODUCCION", region: "Norte", total_skus: 2, criticos: 1, bajo_reorden: 0, optimos: 1, sobrestock: 0, doh_promedio: 16.5, semaforo: "ROJO" }],
  alertas_quiebre: [{ fecha_corte: "2026-12-16", werks: "PL01-STA-CATARINA", nombre_centro: "Planta Santa Catarina (Matriz)", region: "Norte", vkorg: "1000", matnr: "ALEN-CLX-001", maktx: "Cloralex El Rendidor 2L", marca: "Cloralex", linea_negocio: "CONSUMO_B2C", unidad_medida: "CJ", stock_libre_utilizacion: 120, stock_en_transito: 10, punto_reorden: 400, lead_time_dias: 6, venta_diaria_promedio: 40, dias_inventario_disponible: 3, estatus_abasto: "BAJO_REORDEN", deficit_estimado: 390 }],
  alcance: { vkorgs: ["1000"] },
};

export const routes: Routes = {
  kpis_otif: { otif_pct: 86.4, total_embarques: 150, costo_promedio_flete: 4666.67, ocupacion_promedio_pct: 76.7, incidencias_count: 5 },
  rutas: [{ ruta_id: "RUT-NTE-01", canal: "B2C", region: "Norte", total_embarques: 100, otif_pct: 90, costo_flete: 5000, ocupacion: 80, incidencias: 4 }],
  alcance: { vkorgs: ["1000"] },
};

export const forecast: DemandForecast = {
  historico: [{ fecha: "2026-12-15", valor: 500 }, { fecha: "2026-12-16", valor: 520 }],
  pronostico: [
    { fecha: "2026-12-17", valor: 510, min_ic: 0, max_ic: 900 },
    { fecha: "2026-12-18", valor: null, min_ic: null, max_ic: null },
  ],
  estado_modelo: "OK", mensaje: null, unidad_medida: "CJ", intervalos_agregados: false, alcance: { vkorgs: ["1000"] },
};

export const marketing: MarketingInsights = {
  segmentos: [{ riesgo: "ALTO", subcanal: "Canal Tradicional", canal_distribucion: "B2C", clientes: 12, churn_risk_promedio: 0.73, valor_monetario_trimestral_mxn: 1200000 }],
  clientes_accionables: [{ kunnr: "0000100007", name1: "Abarrotera Puebla 007", vkorg: "1000", canal_distribucion: "B2C", subcanal: "Canal Tradicional", region: "Centro", dias_ultima_compra: 64, frecuencia_trimestral: 2, valor_monetario_trimestral_mxn: 85000, diversidad_marcas: 3, churn_risk_score: 0.81, riesgo: "ALTO", next_best_brand: "Ensueño", propension_compra_cruzada: null, origen_recomendacion: "TOP_SEGMENTO" }],
  alcance: { vkorgs: ["1000"] },
};

export const viewer: Me = { email: "viewer.b2c@grupoalen.example", rol: "Viewer", vkorgs_asignados: ["1000"], permisos: ["VIEW_SALES", "VIEW_SUPPLY_ROUTES"] };
export const owner: Me = { email: "owner@grupoalen.example", rol: "Owner", vkorgs_asignados: ["1000", "2000", "3000"], permisos: ["EXPORT_DATA", "VIEW_CROSS_SELL_AI", "VIEW_FORECAST", "VIEW_SALES", "VIEW_SUPPLY_ROUTES"] };
