// Contrato de la API (SPEC §7 y §11). Espejo de src/api/schemas/*.py.
// Si cambia un schema de Pydantic, actualiza este archivo (tests/contract.test.ts lo vigila con fixtures).

export type Canal = "B2C" | "B2B";
export type CanalFiltro = "ALL" | Canal;
export type Riesgo = "ALTO" | "MEDIO" | "BAJO";
export type EstatusAbasto = "CRITICO_QUIEBRE" | "BAJO_REORDEN" | "OPTIMO" | "SOBRESTOCK";
export type Permiso = "VIEW_SALES" | "VIEW_CROSS_SELL_AI" | "VIEW_SUPPLY_ROUTES" | "VIEW_FORECAST" | "EXPORT_DATA";

export interface Alcance { vkorgs: string[] }

export interface Me {
  email: string;
  rol: "Owner" | "Admin" | "Analyst" | "Viewer";
  vkorgs_asignados: string[];
  permisos: Permiso[];
}

export interface SalesPoint {
  fecha: string;
  canal_distribucion: Canal;
  unidad_medida: "CJ" | "TON";
  tipo_registro: "REAL" | "SIMULADO_PLAN";
  venta_neta_mxn: number;
  volumen_total: number;
  margen_bruto_mxn: number;
}

export interface DailySales {
  kpis: { venta_total: number; volumen: { CJ: number; TON: number }; margen_pct: number | null; yoy_growth: number | null };
  series: SalesPoint[];
  alcance: Alcance;
}

export interface CrossSellPair {
  vkorg: string;
  producto_a: string;
  producto_a_desc: string;
  marca_a: string;
  producto_b: string;
  producto_b_desc: string;
  marca_b: string;
  frecuencia: number;
  soporte: number;
  confianza: number;
  lift: number;
}

export interface CrossSellOpportunity {
  kunnr: string;
  name1: string;
  vkorg: string;
  subcanal: string;
  next_best_brand: string;
  propension_compra_cruzada: number | null;
  origen_recomendacion: string;
  churn_risk_score: number | null;
}

export interface CrossSell {
  pairs: CrossSellPair[];
  oportunidades: CrossSellOpportunity[];
  fallback: "TOP_SEGMENTO" | null;
  mensaje: string | null;
  alcance: Alcance;
}

export interface InventoryItem {
  fecha_corte: string;
  werks: string;
  nombre_centro: string;
  region: string;
  vkorg: string;
  matnr: string;
  maktx: string;
  marca: string;
  linea_negocio: string;
  unidad_medida: "CJ" | "TON";
  stock_libre_utilizacion: number;
  stock_en_transito: number;
  punto_reorden: number;
  lead_time_dias: number;
  venta_diaria_promedio: number;
  dias_inventario_disponible: number | null;
  estatus_abasto: EstatusAbasto;
  deficit_estimado: number;
}

export interface PlantSummary {
  werks: string;
  nombre_centro: string;
  tipo_centro: string;
  region: string;
  total_skus: number;
  criticos: number;
  bajo_reorden: number;
  optimos: number;
  sobrestock: number;
  doh_promedio: number | null;
  semaforo: "ROJO" | "AMARILLO" | "VERDE";
}

export interface Inventory {
  fecha_corte: string | null;
  resumen_plantas: PlantSummary[];
  alertas_quiebre: InventoryItem[];
  alcance: Alcance;
}

export interface RouteMetrics {
  ruta_id: string;
  canal: Canal;
  region: string;
  total_embarques: number;
  otif_pct: number | null;
  costo_flete: number | null;
  ocupacion: number | null;
  incidencias: number;
}

export interface Routes {
  kpis_otif: {
    otif_pct: number | null;
    total_embarques: number;
    costo_promedio_flete: number | null;
    ocupacion_promedio_pct: number | null;
    incidencias_count: number;
  };
  rutas: RouteMetrics[];
  alcance: Alcance;
}

// SPEC §12 E8 · GET /api/v1/logistics/deliveries-map
export interface MapPlant {
  werks: string;
  nombre_centro: string;
  tipo_centro: "PLANTA_PRODUCCION" | "CEDIS";
  latitud: number;
  longitud: number;
  total_embarques: number;
}

export interface DeliveryFlow {
  werks_origen: string;
  ciudad: string;
  region_destino: string;
  pais: string;
  latitud: number;
  longitud: number;
  total_embarques: number;
  otif_pct: number | null;
  en_ruta: number;
  incidencias: number;
  costo_promedio_flete: number | null;
}

export interface DeliveriesMap {
  plantas: MapPlant[];
  flujos: DeliveryFlow[];
  alcance: Alcance;
}

export interface ForecastPoint { fecha: string; valor: number | null; min_ic: number | null; max_ic: number | null }

export interface DemandForecast {
  historico: { fecha: string; valor: number }[];
  pronostico: ForecastPoint[];
  estado_modelo: "OK" | "SKU_EN_MADURACION";
  mensaje: string | null;
  unidad_medida: "CJ" | "TON";
  intervalos_agregados: boolean;
  alcance: Alcance;
}

export interface Segmento {
  riesgo: Riesgo;
  subcanal: string;
  canal_distribucion: Canal;
  clientes: number;
  churn_risk_promedio: number | null;
  valor_monetario_trimestral_mxn: number;
}

export interface ClienteAccionable {
  kunnr: string;
  name1: string;
  vkorg: string;
  canal_distribucion: Canal;
  subcanal: string;
  region: string;
  dias_ultima_compra: number | null;
  frecuencia_trimestral: number;
  valor_monetario_trimestral_mxn: number;
  diversidad_marcas: number;
  churn_risk_score: number | null;
  riesgo: Riesgo;
  next_best_brand: string | null;
  propension_compra_cruzada: number | null;
  origen_recomendacion: string;
}

export interface MarketingInsights { segmentos: Segmento[]; clientes_accionables: ClienteAccionable[]; alcance: Alcance }

export type VistaExport = "venta_diaria" | "cross_sell" | "abastecimiento" | "rutas";

export interface ExportJob {
  job_id: string;
  status: "queued" | "running" | "ready" | "failed";
  download_url: string | null;
  archivos: string[];
  row_count: number | null;
  mensaje: string | null;
}
