"""Mandatory vkorg filtering across all queries (CLAUDE.md §2, SPEC §7)."""
from tests.conftest import auth


def test_viewer_queries_only_own_vkorg(client, runner):
    r = client.get("/api/v1/sales/daily", headers=auth("viewer"))
    assert r.status_code == 200
    assert r.json()["alcance"]["vkorgs"] == ["1000"]
    for call in runner.calls:
        assert call.params["vkorgs"] == ["1000"]


def test_viewer_cannot_request_foreign_vkorg(client, runner):
    r = client.get("/api/v1/sales/daily?vkorg=2000", headers=auth("viewer"))
    assert r.status_code == 403
    assert r.json()["error"]["code"] == "TENANT_FORBIDDEN"
    assert runner.calls == []


def test_viewer_cannot_switch_channel(client, runner):
    r = client.get("/api/v1/sales/daily?canal=B2B", headers=auth("viewer"))
    assert r.status_code == 403
    assert runner.calls == []


def test_viewer_b2b_inventory_scoped(client, runner):
    r = client.get("/api/v1/supply/inventory", headers=auth("viewer_b2b"))
    assert r.status_code == 200
    assert runner.calls_for("inventory")[0].params["vkorgs"] == ["2000"]


def test_analyst_channel_intersection(client, runner):
    client.get("/api/v1/sales/cross-sell?canal=B2C", headers=auth("analyst"))
    assert runner.calls_for("cross_sell_pairs")[0].params["vkorgs"] == ["1000"]  # 3000 no asignado


def test_owner_sees_all(client, runner):
    client.get("/api/v1/logistics/routes", headers=auth("owner"))
    assert runner.calls_for("routes")[0].params["vkorgs"] == ["1000", "2000", "3000"]


def test_export_is_tenant_filtered(client, runner):
    r = client.post("/api/v1/exports", headers=auth("admin"),
                    json={"vista": "venta_diaria", "filtros": {"canal": "B2B"}, "formato": "CSV"})
    assert r.status_code == 200, r.text
    assert runner.calls_for("export_count")[0].params["vkorgs"] == ["2000"]
    export_sql = runner.started[0].sql
    assert "vkorg IN UNNEST(@vkorgs)" in export_sql
    assert runner.started[0].params["vkorgs"] == ["2000"]


def test_invalid_vkorg_is_422(client):
    r = client.get("/api/v1/sales/daily?vkorg=9999", headers=auth("owner"))
    assert r.status_code == 422


def test_audit_records_denials_and_scope(client, audit):
    client.get("/api/v1/ai/marketing-insights", headers=auth("viewer"))
    client.get("/api/v1/sales/daily", headers=auth("viewer"))
    denied, ok = audit.events[-2], audit.events[-1]
    assert (denied.resultado, denied.status_code, denied.permiso) == ("DENEGADO", 403, "VIEW_CROSS_SELL_AI")
    assert denied.endpoint == "/api/v1/ai/marketing-insights"
    assert (ok.resultado, ok.vkorgs, ok.email) == ("PERMITIDO", ["1000"], "viewer.b2c@grupoalen.example")


def test_deliveries_map_is_tenant_filtered(client, runner):
    """SPEC §12 E8: map adheres to assigned vkorg and channel (Viewer B2C → 1000 only)."""
    client.get("/api/v1/logistics/deliveries-map", headers=auth("viewer"))
    assert runner.calls_for("deliveries_map")[0].params["vkorgs"] == ["1000"]
    r = client.get("/api/v1/logistics/deliveries-map?vkorg=2000", headers=auth("viewer"))
    assert r.status_code == 403
    assert r.json()["error"]["code"] == "TENANT_FORBIDDEN"
    client.get("/api/v1/logistics/deliveries-map?canal=B2B", headers=auth("admin"))
    assert runner.calls_for("deliveries_map")[-1].params["vkorgs"] == ["2000"]
