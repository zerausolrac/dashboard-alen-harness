"""Service business rules (SPEC §3, §8)."""
from datetime import date

import pytest

from api.config import Settings
from api.core.bigquery_client import ExportJobStatus
from api.core.errors import BadRequestError, NotFoundError
from api.core.tenant_query import TenantQuery
from api.schemas.ai import SKU_EN_MADURACION
from api.schemas.exports import ExportRequest
from api.services import (cross_sell_service, export_service, forecast_service, logistics_service,
                          sales_service, supply_service)
from rbac.roles import Role
from rbac.tenant_scope import TenantScope, User
from tests import sample_rows
from tests.fakes import FakeRunner, FakeStorage

S = Settings(app_env="test", auth_mode="static", static_tokens_file="-", export_bucket="alen-exports-test")
SCOPE = TenantScope(("1000", "2000"))
ADMIN = User("admin@grupoalen.example", Role.ADMIN, frozenset({"1000", "2000"}))


def tq(**responses):
    runner = FakeRunner(responses={**sample_rows.default_responses(), **responses})
    return TenantQuery(runner), runner


# ---------------------------------------------------------------- DR-1
def test_sales_kpis_never_mix_units_and_compute_yoy():
    q, runner = tq(sales_daily_total=[{"venta_neta_mxn": 2500.0}])
    r = sales_service.daily_sales(q, S, SCOPE, canal=None, marca=None, region=None,
                                  start=date(2026, 12, 1), end=date(2026, 12, 31))
    assert r.kpis.venta_total == 5000.0
    assert (r.kpis.volumen.CJ, r.kpis.volumen.TON) == (22.0, 2.5)
    assert r.kpis.margen_pct == 32.0
    assert r.kpis.yoy_growth == 100.0
    prev = runner.calls_for("sales_daily_total")[0].params
    assert (prev["start_date"], prev["end_date"]) == (date(2025, 12, 1), date(2025, 12, 31))


def test_sales_no_yoy_before_2025():
    q, runner = tq()
    r = sales_service.daily_sales(q, S, SCOPE, canal="B2C", marca=None, region=None,
                                  start=date(2025, 1, 1), end=date(2025, 3, 31))
    assert r.kpis.yoy_growth is None
    assert runner.calls_for("sales_daily_total") == []


def test_sales_empty_selection():
    q, _ = tq(sales_daily_series=[])
    r = sales_service.daily_sales(q, S, SCOPE, canal="B2C", marca="Pinol", region=None,
                                  start=date(2026, 1, 1), end=date(2026, 1, 31))
    assert r.series == [] and r.kpis.venta_total == 0 and r.kpis.margen_pct is None


def test_sales_range_validation():
    q, _ = tq()
    with pytest.raises(BadRequestError):
        sales_service.daily_sales(q, S, SCOPE, canal=None, marca=None, region=None,
                                  start=date(2027, 6, 1), end=date(2028, 1, 1))


# ---------------------------------------------------------------- DR-2
def test_cross_sell_fallback_to_segment_top():
    calls = []

    def pairs(p):
        calls.append(p["marca_base"])
        return [] if p["marca_base"] == "Microdyn" else [sample_rows.PAIR]

    q, runner = tq(cross_sell_pairs=pairs)
    r = cross_sell_service.cross_sell(q, SCOPE, canal="B2C", marca_base="Microdyn", min_lift=1.2)
    assert calls == ["Microdyn", None]
    assert r.fallback == "TOP_SEGMENTO" and "historial suficiente" in r.mensaje
    assert runner.calls_for("cross_sell_pairs")[1].params["limit"] == cross_sell_service.FALLBACK_LIMIT
    assert runner.calls_for("cross_sell_opportunities")[0].params["marcas_destino"] == []


def test_cross_sell_opportunities_target_affine_brands():
    q, runner = tq()
    cross_sell_service.cross_sell(q, SCOPE, canal="B2C", marca_base="Cloralex", min_lift=1.2)
    assert runner.calls_for("cross_sell_opportunities")[0].params["marcas_destino"] == ["Pinol"]


# ---------------------------------------------------------------- DR-3
def test_inventory_alerts_and_semaphore():
    q, _ = tq()
    r = supply_service.inventory(q, SCOPE, werks=None, estatus_abasto=None, linea_negocio=None)
    plants = {p.werks: p for p in r.resumen_plantas}
    assert plants["PL01-STA-CATARINA"].semaforo == "ROJO"
    assert plants["PL03-TOLUCA"].semaforo == "AMARILLO"
    assert [a.matnr for a in r.alertas_quiebre] == ["ALEN-CLX-001"]  # DOH 3 < lead time 6


def test_alert_when_doh_below_lead_time_even_if_not_critical():
    row = {**sample_rows.INVENTORY[1], "dias_inventario_disponible": 4.0, "lead_time_dias": 5,
           "estatus_abasto": "BAJO_REORDEN"}
    q, _ = tq(inventory=[row])
    r = supply_service.inventory(q, SCOPE, werks=None, estatus_abasto=None, linea_negocio=None)
    assert len(r.alertas_quiebre) == 1


def test_routes_weighted_kpis():
    q, runner = tq()
    r = logistics_service.routes(q, SCOPE, canal="B2C", region=None, month="2026-11")
    assert r.kpis_otif.otif_pct == round(121 / 140 * 100, 2)
    assert r.kpis_otif.costo_promedio_flete == round(700000 / 150, 2)
    assert r.kpis_otif.ocupacion_promedio_pct == round(11500 / 150, 2)
    assert r.rutas[0].otif_pct == 90.0
    assert runner.calls_for("routes")[0].params["mes"] == date(2026, 11, 1)


def test_deliveries_map_aggregates_plants_and_never_invents_otif():
    q, runner = tq()
    r = logistics_service.deliveries_map(q, SCOPE, canal="B2C", region="Norte", month="2026-11")
    plantas = {p.werks: p for p in r.plantas}
    assert plantas["PL01-STA-CATARINA"].total_embarques == 150  # 120 + 30
    assert plantas["PL03-TOLUCA"].total_embarques == 50
    flujos = {f.ciudad: f for f in r.flujos}
    assert flujos["Monterrey"].otif_pct == 92.0
    assert flujos["Monterrey"].costo_promedio_flete == 5000.0
    assert flujos["Saltillo"].otif_pct is None          # sin entregas cerradas: no se reporta 0 %
    assert flujos["Saltillo"].en_ruta == 30
    assert flujos["Puebla"].otif_pct == 70.0
    params = runner.calls_for("deliveries_map")[0].params
    assert params["mes"] == date(2026, 11, 1) and params["region"] == "Norte" and params["canal"] == "B2C"


# ---------------------------------------------------------------- DR-4
def test_forecast_keeps_nulls_never_zero_and_clamps_lower_bound():
    q, _ = tq()
    r = forecast_service.demand_forecast(q, S, SCOPE, canal="B2C", marca=None, horizonte_dias=90)
    assert r.estado_modelo == "OK"
    assert r.pronostico[0].min_ic == 0.0
    assert r.pronostico[1].valor is None and r.pronostico[1].max_ic is None
    assert r.intervalos_agregados is True and r.unidad_medida == "CJ"


def test_forecast_new_sku_is_maturing():
    q, _ = tq(forecast_values=[])
    r = forecast_service.demand_forecast(q, S, SCOPE, canal="B2C", marca="Cloralex", horizonte_dias=90)
    assert r.estado_modelo == "SKU_EN_MADURACION"
    assert r.mensaje == SKU_EN_MADURACION
    assert r.pronostico == []


def test_forecast_horizon_bounds():
    q, _ = tq()
    with pytest.raises(BadRequestError):
        forecast_service.demand_forecast(q, S, SCOPE, canal="B2C", marca=None, horizonte_dias=0)


# ---------------------------------------------------------------- DR-5
def _export(count: int, state="DONE"):
    runner = FakeRunner(responses={**sample_rows.default_responses(), "export_count": [{"n": count}]},
                        job_state=ExportJobStatus(state))
    req = ExportRequest(vista="venta_diaria", filtros={"canal": "B2C"}, formato="CSV")
    resp = export_service.create_export(TenantQuery(runner), runner, FakeStorage(), S, ADMIN,
                                        TenantScope(("1000",)), req)
    return resp, runner


def test_export_sync_under_threshold():
    resp, runner = _export(50_000)
    assert resp.status == "ready" and resp.download_url.startswith("https://")
    assert "EXPORT DATA" in runner.started[0].sql and "format = 'CSV'" in runner.started[0].sql
    insert = runner.calls_for("export_jobs_insert")[0].params
    assert insert["status"] == "ready" and insert["email"] == ADMIN.email


def test_export_async_over_threshold():
    resp, runner = _export(50_001, state="RUNNING")
    assert resp.status == "queued" and resp.download_url is None
    assert "50,001" in resp.mensaje
    assert runner.calls_for("export_jobs_insert")[0].params["status"] == "queued"


def test_export_requires_valid_bucket():
    from api.core.errors import DataSourceError
    bad = Settings(app_env="test", auth_mode="static", static_tokens_file="-", export_bucket="Bad Bucket'")
    runner = FakeRunner(responses=sample_rows.default_responses())
    with pytest.raises(DataSourceError):
        export_service.create_export(TenantQuery(runner), runner, FakeStorage(), bad, ADMIN, TenantScope(("1000",)),
                                     ExportRequest(vista="rutas"))
    assert runner.started == []


def test_export_status_only_for_owner_of_job():
    runner = FakeRunner(responses={"export_jobs_get": []})
    with pytest.raises(NotFoundError):
        export_service.get_export(runner, FakeStorage(), S, ADMIN, "b" * 32)


def test_export_status_ready():
    runner = FakeRunner(responses=sample_rows.default_responses())
    r = export_service.get_export(runner, FakeStorage(), S, ADMIN, "a" * 32)
    assert r.status == "ready" and r.archivos
