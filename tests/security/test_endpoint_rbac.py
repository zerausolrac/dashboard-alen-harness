"""End-to-end RBAC across the API (SPEC §9, §10 Phase 4)."""
import pytest

from rbac.endpoint_policy import ENDPOINT_PERMISSIONS
from rbac.permissions import has_permission
from tests.conftest import USERS, auth

JOB = "a" * 32
# Minimum valid request for each registered endpoint.
REQUESTS = {
    ("GET", "/api/v1/me"): ("/api/v1/me", None),
    ("GET", "/api/v1/sales/daily"): ("/api/v1/sales/daily", None),
    ("GET", "/api/v1/sales/cross-sell"): ("/api/v1/sales/cross-sell?canal=B2C", None),
    ("GET", "/api/v1/supply/inventory"): ("/api/v1/supply/inventory", None),
    ("GET", "/api/v1/logistics/routes"): ("/api/v1/logistics/routes", None),
    ("GET", "/api/v1/logistics/deliveries-map"): ("/api/v1/logistics/deliveries-map", None),
    ("GET", "/api/v1/ai/demand-forecast"): ("/api/v1/ai/demand-forecast?canal=B2C", None),
    ("GET", "/api/v1/ai/marketing-insights"): ("/api/v1/ai/marketing-insights", None),
    ("POST", "/api/v1/exports"): ("/api/v1/exports", {"vista": "rutas", "formato": "CSV"}),
    ("GET", "/api/v1/exports/{job_id}"): (f"/api/v1/exports/{JOB}", None),
}


def _call(client, method, url, body, who):
    return client.request(method, url, json=body, headers=auth(who) if who else {})


def test_every_api_route_is_registered(client):
    paths = client.app.openapi()["paths"]
    routes = {(m.upper(), p) for p, ops in paths.items() for m in ops if p.startswith("/api/v1")}
    assert routes == set(ENDPOINT_PERMISSIONS)
    assert set(REQUESTS) == set(ENDPOINT_PERMISSIONS)


@pytest.mark.parametrize("who", list(USERS))
@pytest.mark.parametrize("endpoint", list(REQUESTS), ids=lambda e: f"{e[0]} {e[1]}")
def test_permission_enforced(client, endpoint, who):
    method, _ = endpoint
    url, body = REQUESTS[endpoint]
    resp = _call(client, method, url, body, who)
    perm = ENDPOINT_PERMISSIONS[endpoint]
    allowed = perm is None or has_permission(USERS[who].role, perm)
    if allowed:
        assert resp.status_code != 403, resp.text
        assert resp.status_code in (200, 404), resp.text  # 404: job ajeno al usuario
    else:
        assert resp.status_code == 403, resp.text
        assert resp.json()["error"]["code"] == "FORBIDDEN"


@pytest.mark.parametrize("endpoint", list(REQUESTS), ids=lambda e: f"{e[0]} {e[1]}")
def test_unauthenticated_is_401(client, endpoint):
    url, body = REQUESTS[endpoint]
    assert _call(client, endpoint[0], url, body, None).status_code == 401


def test_viewer_cannot_access_marketing_insights(client):
    """SPEC §10 Phase 4."""
    r = client.get("/api/v1/ai/marketing-insights", headers=auth("viewer"))
    assert r.status_code == 403


def test_viewer_cannot_export_csv(client, runner):
    """SPEC §10 Phase 4: Viewer cannot export and nothing executes in BigQuery."""
    r = client.post("/api/v1/exports", json={"vista": "venta_diaria", "formato": "CSV"}, headers=auth("viewer"))
    assert r.status_code == 403
    assert runner.calls == [] and runner.started == []


def test_analyst_cannot_export(client):
    r = client.post("/api/v1/exports", json={"vista": "venta_diaria", "formato": "CSV"}, headers=auth("analyst"))
    assert r.status_code == 403


def test_denied_requests_never_reach_bigquery(client, runner):
    client.get("/api/v1/sales/cross-sell?canal=B2C", headers=auth("viewer"))
    client.get("/api/v1/ai/demand-forecast?canal=B2C", headers=auth("viewer"))
    assert runner.calls == []
