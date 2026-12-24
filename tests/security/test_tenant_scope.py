"""Isolation by vkorg (SPEC §7, §9, §11 E3/E4)."""
import pytest

from rbac.roles import Role
from rbac.tenant_scope import (ALL_VKORGS, InvalidTenantRequest, TenantAccessError, User, allowed_vkorgs,
                               resolve_scope)

OWNER = User("o@x", Role.OWNER, frozenset())
ANALYST = User("a@x", Role.ANALYST, frozenset({"1000", "2000"}))
VIEWER = User("v@x", Role.VIEWER, frozenset({"1000"}))


def test_owner_sees_all_vkorgs():
    assert allowed_vkorgs(OWNER) == ALL_VKORGS
    assert resolve_scope(OWNER).vkorgs == ("1000", "2000", "3000")


def test_viewer_limited_to_own_vkorg():
    assert resolve_scope(VIEWER).vkorgs == ("1000",)
    assert resolve_scope(VIEWER, canal="B2C").vkorgs == ("1000",)


def test_viewer_cannot_request_other_vkorg():
    with pytest.raises(TenantAccessError):
        resolve_scope(VIEWER, vkorg="2000")


def test_viewer_cannot_switch_to_foreign_channel():
    with pytest.raises(TenantAccessError):
        resolve_scope(VIEWER, canal="B2B")


def test_viewer_with_multiple_vkorgs_is_rejected():
    with pytest.raises(TenantAccessError):
        allowed_vkorgs(User("v@x", Role.VIEWER, frozenset({"1000", "2000"})))


def test_user_without_assignment_is_rejected():
    with pytest.raises(TenantAccessError):
        resolve_scope(User("a@x", Role.ADMIN, frozenset()))


def test_channel_filters_vkorgs():
    assert resolve_scope(OWNER, canal="B2C").vkorgs == ("1000", "3000")
    assert resolve_scope(OWNER, canal="B2B").vkorgs == ("2000",)
    assert resolve_scope(ANALYST, canal="B2C").vkorgs == ("1000",)
    assert resolve_scope(OWNER, canal="ALL").vkorgs == ("1000", "2000", "3000")


def test_unknown_assigned_vkorgs_are_ignored():
    u = User("a@x", Role.ADMIN, frozenset({"9999", "2000"}))
    assert resolve_scope(u).vkorgs == ("2000",)


@pytest.mark.parametrize("canal,vkorg", [("B2X", None), (None, "9999")])
def test_invalid_inputs(canal, vkorg):
    with pytest.raises(InvalidTenantRequest):
        resolve_scope(OWNER, canal=canal, vkorg=vkorg)


def test_vkorg_and_channel_mismatch_is_forbidden():
    with pytest.raises(TenantAccessError):
        resolve_scope(OWNER, canal="B2B", vkorg="1000")
