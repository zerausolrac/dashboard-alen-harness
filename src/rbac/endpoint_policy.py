"""Single registry of endpoint → permission (SPEC §7, §9, §11 E1/E2, §12 E8).

`None` means a valid session is sufficient. tests/security verifies that every
app route under /api/v1 is registered here and enforced.
"""
from rbac.permissions import Permission

API_PREFIX = "/api/v1"

ENDPOINT_PERMISSIONS: dict[tuple[str, str], Permission | None] = {
    ("GET", f"{API_PREFIX}/me"): None,
    ("GET", f"{API_PREFIX}/sales/daily"): Permission.VIEW_SALES,
    ("GET", f"{API_PREFIX}/sales/cross-sell"): Permission.VIEW_CROSS_SELL_AI,
    ("GET", f"{API_PREFIX}/supply/inventory"): Permission.VIEW_SUPPLY_ROUTES,
    ("GET", f"{API_PREFIX}/logistics/routes"): Permission.VIEW_SUPPLY_ROUTES,
    ("GET", f"{API_PREFIX}/logistics/deliveries-map"): Permission.VIEW_SUPPLY_ROUTES,  # SPEC §12 E8
    ("GET", f"{API_PREFIX}/ai/demand-forecast"): Permission.VIEW_FORECAST,
    ("GET", f"{API_PREFIX}/ai/marketing-insights"): Permission.VIEW_CROSS_SELL_AI,
    ("POST", f"{API_PREFIX}/exports"): Permission.EXPORT_DATA,
    ("GET", f"{API_PREFIX}/exports/{{job_id}}"): Permission.EXPORT_DATA,
}


def permission_for(method: str, path_template: str) -> Permission | None:
    return ENDPOINT_PERMISSIONS[(method.upper(), path_template)]
