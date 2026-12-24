"""SPEC §9: literal RBAC matrix."""
import pytest

from rbac.permissions import Permission as P
from rbac.permissions import ROLE_PERMISSIONS, has_permission
from rbac.roles import Role as R

# (funcionalidad SPEC §9, permiso, Owner, Admin, Analyst, Viewer)
SPEC_MATRIX = [
    ("Ver Venta Diaria", P.VIEW_SALES, True, True, True, True),
    ("Ver Cross-Sell y Marketing AI", P.VIEW_CROSS_SELL_AI, True, True, True, False),
    ("Ver Abastecimiento y Rutas", P.VIEW_SUPPLY_ROUTES, True, True, True, True),
    ("Ejecutar / Ver Pronóstico Demanda 2027", P.VIEW_FORECAST, True, True, True, False),
    ("Exportar Datasets (CSV)", P.EXPORT_DATA, True, True, False, False),
]


@pytest.mark.parametrize("feature,perm,owner,admin,analyst,viewer", SPEC_MATRIX, ids=[r[0] for r in SPEC_MATRIX])
def test_matrix_matches_spec(feature, perm, owner, admin, analyst, viewer):
    expected = {R.OWNER: owner, R.ADMIN: admin, R.ANALYST: analyst, R.VIEWER: viewer}
    for role, allowed in expected.items():
        assert has_permission(role, perm) is allowed, f"{role.value} / {feature}"


def test_no_permissions_outside_spec():
    assert set(P) == {row[1] for row in SPEC_MATRIX}
    assert set(ROLE_PERMISSIONS) == set(R)
