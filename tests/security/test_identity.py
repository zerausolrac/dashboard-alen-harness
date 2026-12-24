import pytest

from rbac.identity import AuthError, InMemoryUserDirectory, StaticTokenVerifier, authenticate
from rbac.policy import PermissionDenied, authorize
from rbac.permissions import Permission
from rbac.roles import Role
from rbac.tenant_scope import User

VIEWER = User("viewer@x", Role.VIEWER, frozenset({"1000"}))
DIRECTORY = InMemoryUserDirectory([VIEWER])
VERIFIER = StaticTokenVerifier({"tok-viewer": "viewer@x", "tok-ghost": "ghost@x"})


def test_valid_token_returns_user():
    assert authenticate("Bearer tok-viewer", VERIFIER, DIRECTORY) == VIEWER


@pytest.mark.parametrize("header", [None, "", "Basic abc", "Bearer ", "Bearer wrong"])
def test_invalid_headers(header):
    with pytest.raises(AuthError):
        authenticate(header, VERIFIER, DIRECTORY)


def test_unregistered_user_is_rejected():
    with pytest.raises(AuthError):
        authenticate("Bearer tok-ghost", VERIFIER, DIRECTORY)


def test_authorize_denies_viewer_export():
    with pytest.raises(PermissionDenied):
        authorize(VIEWER, Permission.EXPORT_DATA)
    authorize(VIEWER, Permission.VIEW_SALES)
