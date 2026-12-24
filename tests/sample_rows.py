"""Sample rows matching the exact schema of each SQL query in src/api/sql."""


def sales_series(_p=None):
    return [
        {"fecha": "2026-12-01", "canal_distribucion": "B2C", "unidad_medida": "CJ", "tipo_registro": "REAL",
         "venta_neta_mxn": 1000.0, "volumen_total": 10.0, "margen_bruto_mxn": 400.0},
        {"fecha": "2026-12-01", "canal_distribucion": "B2B", "unidad_medida": "TON", "tipo_registro": "REAL",
         "venta_neta_mxn": 3000.0, "volumen_total": 2.5, "margen_bruto_mxn": 900.0},
        {"fecha": "2026-12-20", "canal_distribucion": "B2C", "unidad_medida": "CJ", "tipo_registro": "SIMULADO_PLAN",
         "venta_neta_mxn": 1000.0, "volumen_total": 12.0, "margen_bruto_mxn": 300.0},
    ]


PAIR = {"vkorg": "1000", "producto_a": "ALEN-CLX-001", "producto_a_desc": "Cloralex El Rendidor 2L (Caja 6)",
        "marca_a": "Cloralex", "producto_b": "ALEN-PIN-002", "producto_b_desc": "Pinol Aromas Lavanda 1L (Caja 12)",
        "marca_b": "Pinol", "frecuencia_conjunta": 695, "soporte_pct": 4.8, "confianza_pct": 21.3, "lift": 1.46}

OPPORTUNITY = {"kunnr": "0000100001", "name1": "Autoservicios Monterrey 001", "vkorg": "1000",
               "subcanal": "Autoservicio", "next_best_brand": "Ensueño", "propension_compra_cruzada": 0.31,
               "origen_recomendacion": "AFINIDAD", "churn_risk_score": 0.12}

INVENTORY = [
    {"fecha_corte": "2026-12-16", "werks": "PL01-STA-CATARINA", "nombre_centro": "Planta Santa Catarina (Matriz)",
     "tipo_centro": "PLANTA_PRODUCCION", "region": "Norte", "vkorg": "1000", "canal_distribucion": "B2C",
     "matnr": "ALEN-CLX-001", "maktx": "Cloralex El Rendidor 2L (Caja 6)", "marca": "Cloralex",
     "linea_negocio": "CONSUMO_B2C", "unidad_medida": "CJ", "stock_libre_utilizacion": 120.0,
     "stock_en_transito": 10.0, "punto_reorden": 400.0, "lead_time_dias": 6, "venta_diaria_promedio": 40.0,
     "dias_inventario_disponible": 3.0, "estatus_abasto": "CRITICO_QUIEBRE", "deficit_estimado": 390.0},
    {"fecha_corte": "2026-12-16", "werks": "PL01-STA-CATARINA", "nombre_centro": "Planta Santa Catarina (Matriz)",
     "tipo_centro": "PLANTA_PRODUCCION", "region": "Norte", "vkorg": "1000", "canal_distribucion": "B2C",
     "matnr": "ALEN-PIN-001", "maktx": "Pinol Original 1L (Caja 12)", "marca": "Pinol",
     "linea_negocio": "CONSUMO_B2C", "unidad_medida": "CJ", "stock_libre_utilizacion": 900.0,
     "stock_en_transito": 0.0, "punto_reorden": 300.0, "lead_time_dias": 5, "venta_diaria_promedio": 30.0,
     "dias_inventario_disponible": 30.0, "estatus_abasto": "OPTIMO", "deficit_estimado": 0.0},
    {"fecha_corte": "2026-12-16", "werks": "PL03-TOLUCA", "nombre_centro": "Planta Toluca",
     "tipo_centro": "PLANTA_PRODUCCION", "region": "Centro", "vkorg": "1000", "canal_distribucion": "B2C",
     "matnr": "ALEN-ENS-001", "maktx": "Ensueño Max Primavera 850ml (Caja 12)", "marca": "Ensueño",
     "linea_negocio": "CONSUMO_B2C", "unidad_medida": "CJ", "stock_libre_utilizacion": 250.0,
     "stock_en_transito": 0.0, "punto_reorden": 260.0, "lead_time_dias": 4, "venta_diaria_promedio": 20.0,
     "dias_inventario_disponible": 12.5, "estatus_abasto": "BAJO_REORDEN", "deficit_estimado": 0.0},
]

ROUTES = [
    {"ruta_id": "RUT-NTE-01", "canal": "B2C", "region": "Norte", "total_embarques": 100, "embarques_cerrados": 90,
     "embarques_a_tiempo": 81, "costo_total_flete_mxn": 500000.0, "ocupacion_ponderada": 8000.0,
     "incidencias_count": 4},
    {"ruta_id": "RUT-CTR-02", "canal": "B2C", "region": "Centro", "total_embarques": 50, "embarques_cerrados": 50,
     "embarques_a_tiempo": 40, "costo_total_flete_mxn": 200000.0, "ocupacion_ponderada": 3500.0,
     "incidencias_count": 1},
]

# SPEC §12 E8 · deliveries_map.sql rows (two destinations from Santa Catarina, one from Toluca)
_STA = {"werks_origen": "PL01-STA-CATARINA", "nombre_centro": "Planta Santa Catarina (Matriz)",
        "tipo_centro": "PLANTA_PRODUCCION", "latitud_origen": 25.6733, "longitud_origen": -100.458}
DELIVERIES_MAP = [
    {**_STA, "ciudad": "Monterrey", "region_destino": "Norte", "pais": "MX", "latitud_destino": 25.6866,
     "longitud_destino": -100.3161, "total_embarques": 120, "embarques_cerrados": 100, "embarques_a_tiempo": 92,
     "en_ruta": 2, "incidencias_count": 3, "costo_total_flete_mxn": 600000.0},
    {**_STA, "ciudad": "Saltillo", "region_destino": "Norte", "pais": "MX", "latitud_destino": 25.4232,
     "longitud_destino": -101.0053, "total_embarques": 30, "embarques_cerrados": 0, "embarques_a_tiempo": 0,
     "en_ruta": 30, "incidencias_count": 0, "costo_total_flete_mxn": 0.0},
    {"werks_origen": "PL03-TOLUCA", "nombre_centro": "Planta Toluca", "tipo_centro": "PLANTA_PRODUCCION",
     "latitud_origen": 19.2826, "longitud_origen": -99.6557, "ciudad": "Puebla", "region_destino": "Centro",
     "pais": "MX", "latitud_destino": 19.0414, "longitud_destino": -98.2063, "total_embarques": 50,
     "embarques_cerrados": 50, "embarques_a_tiempo": 35, "en_ruta": 0, "incidencias_count": 5,
     "costo_total_flete_mxn": 250000.0},
]
FORECAST_HISTORY = [{"fecha": "2026-12-15", "volumen_total": 500.0}, {"fecha": "2026-12-16", "volumen_total": 520.0}]
FORECAST_VALUES = [
    {"fecha": "2026-12-17", "forecast_value": 510.0, "prediction_interval_lower_bound": -20.0,
     "prediction_interval_upper_bound": 900.0, "series": 3},
    {"fecha": "2026-12-18", "forecast_value": None, "prediction_interval_lower_bound": None,
     "prediction_interval_upper_bound": None, "series": 3},
]

SEGMENTS = [{"riesgo": "ALTO", "subcanal": "Canal Tradicional", "canal_distribucion": "B2C", "clientes": 12,
             "churn_risk_promedio": 0.7312, "valor_monetario_trimestral_mxn": 1200000.0}]
CLIENTS = [{"kunnr": "0000100007", "name1": "Abarrotera Puebla 007", "vkorg": "1000", "canal_distribucion": "B2C",
            "subcanal": "Canal Tradicional", "region": "Centro", "dias_ultima_compra": 64, "frecuencia_trimestral": 2,
            "valor_monetario_trimestral_mxn": 85000.0, "diversidad_marcas": 3, "churn_risk_score": 0.81,
            "riesgo": "ALTO", "next_best_brand": "Ensueño", "propension_compra_cruzada": None,
            "origen_recomendacion": "TOP_SEGMENTO"}]


def default_responses():
    return {
        "sales_daily_series": sales_series,
        "sales_daily_total": [{"venta_neta_mxn": 4000.0}],
        "cross_sell_pairs": [PAIR],
        "cross_sell_opportunities": [OPPORTUNITY],
        "inventory": INVENTORY,
        "routes": ROUTES,
        "deliveries_map": DELIVERIES_MAP,
        "forecast_history": FORECAST_HISTORY,
        "forecast_values": FORECAST_VALUES,
        "marketing_segments": SEGMENTS,
        "marketing_clients": CLIENTS,
        "export_count": [{"n": 1200}],
        "export_jobs_insert": [],
        "export_jobs_get": [{"job_id": "a" * 32, "email": "admin@grupoalen.example", "vista": "venta_diaria",
                             "status": "queued", "row_count": 80000, "bq_job_id": "bqjob_1",
                             "gcs_uri": "gs://alen-exports-test/exports/" + "a" * 32 + "/"}],
    }
