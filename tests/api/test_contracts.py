"""200 OK response shapes per SPEC §7 / §11."""
from tests.conftest import auth


def test_me(client):
    r = client.get("/api/v1/me", headers=auth("viewer")).json()
    assert r == {"email": "viewer.b2c@grupoalen.example", "rol": "Viewer", "vkorgs_asignados": ["1000"],
                 "permisos": ["VIEW_SALES", "VIEW_SUPPLY_ROUTES"]}


def test_sales_daily(client):
    r = client.get("/api/v1/sales/daily?start_date=2026-12-01&end_date=2026-12-31", headers=auth("owner"))
    assert r.status_code == 200
    body = r.json()
    assert set(body["kpis"]) == {"venta_total", "volumen", "margen_pct", "yoy_growth"}
    assert body["kpis"]["volumen"] == {"CJ": 22.0, "TON": 2.5}
    assert {p["tipo_registro"] for p in body["series"]} == {"REAL", "SIMULADO_PLAN"}


def test_cross_sell(client):
    body = client.get("/api/v1/sales/cross-sell?canal=B2C&marca_base=Cloralex", headers=auth("admin")).json()
    pair = body["pairs"][0]
    assert {"producto_a", "producto_b", "confianza", "lift"} <= set(pair)
    assert body["oportunidades"][0]["next_best_brand"] == "Ensueño"
    assert body["fallback"] is None


def test_cross_sell_requires_canal(client):
    assert client.get("/api/v1/sales/cross-sell", headers=auth("admin")).status_code == 422


def test_inventory(client):
    body = client.get("/api/v1/supply/inventory", headers=auth("owner")).json()
    assert {"resumen_plantas", "alertas_quiebre"} <= set(body)
    assert body["fecha_corte"] == "2026-12-16"


def test_routes(client):
    body = client.get("/api/v1/logistics/routes?canal=B2C&month=2026-11", headers=auth("viewer")).json()
    assert set(body["kpis_otif"]) >= {"otif_pct"}
    assert set(body["rutas"][0]) >= {"ruta_id", "otif_pct", "costo_flete", "ocupacion"}


def test_routes_bad_month(client):
    assert client.get("/api/v1/logistics/routes?month=2026-13", headers=auth("owner")).status_code == 422


def test_deliveries_map(client):
    body = client.get("/api/v1/logistics/deliveries-map?canal=B2C&month=2026-11", headers=auth("viewer")).json()
    assert set(body) == {"plantas", "flujos", "alcance"}
    assert set(body["plantas"][0]) == {"werks", "nombre_centro", "tipo_centro", "latitud", "longitud", "total_embarques"}
    assert set(body["flujos"][0]) == {"werks_origen", "ciudad", "region_destino", "pais", "latitud", "longitud",
                                      "total_embarques", "otif_pct", "en_ruta", "incidencias", "costo_promedio_flete"}


def test_deliveries_map_bad_params(client):
    assert client.get("/api/v1/logistics/deliveries-map?month=2026-13", headers=auth("owner")).status_code == 422
    assert client.get("/api/v1/logistics/deliveries-map?region=Marte", headers=auth("owner")).status_code == 422


def test_demand_forecast(client):
    body = client.get("/api/v1/ai/demand-forecast?canal=B2B&horizonte_dias=30", headers=auth("analyst")).json()
    assert set(body["pronostico"][0]) == {"fecha", "valor", "min_ic", "max_ic"}
    assert body["unidad_medida"] == "TON"


def test_demand_forecast_horizon_limit(client):
    r = client.get("/api/v1/ai/demand-forecast?canal=B2C&horizonte_dias=381", headers=auth("owner"))
    assert r.status_code == 422


def test_marketing_insights(client):
    body = client.get("/api/v1/ai/marketing-insights?riesgo=ALTO", headers=auth("analyst")).json()
    assert {"segmentos", "clientes_accionables"} <= set(body)


def test_sales_date_range_validation(client):
    r = client.get("/api/v1/sales/daily?start_date=2024-12-01&end_date=2025-01-31", headers=auth("owner"))
    assert r.status_code == 422
    r = client.get("/api/v1/sales/daily?start_date=2026-02-01&end_date=2026-01-01", headers=auth("owner"))
    assert r.status_code == 422


def test_export_rejects_unknown_fields_and_formats(client):
    h = auth("admin")
    assert client.post("/api/v1/exports", headers=h, json={"vista": "rutas", "formato": "PARQUET"}).status_code == 422
    assert client.post("/api/v1/exports", headers=h,
                       json={"vista": "rutas", "filtros": {"sql": "DROP"}}).status_code == 422


def test_export_status_bad_job_id(client):
    assert client.get("/api/v1/exports/../../x", headers=auth("admin")).status_code in (404, 422)
    assert client.get("/api/v1/exports/XYZ", headers=auth("admin")).status_code == 422


def test_data_source_error_is_503(client, runner):
    runner.fail_labels.add("routes")
    r = client.get("/api/v1/logistics/routes", headers=auth("owner"))
    assert r.status_code == 503
    assert r.json()["error"]["code"] == "DATA_SOURCE_UNAVAILABLE"
