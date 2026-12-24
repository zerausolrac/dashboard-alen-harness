"""Authorization decisions, independent of web framework."""
from rbac.permissions import Permission, has_permission
from rbac.tenant_scope import User


class PermissionDenied(Exception):
    def __init__(self, permission: Permission, message: str | None = None):
        self.permission = permission
        super().__init__(message or f"Role lacks permission {permission.value}")


def authorize(user: User, permission: Permission) -> None:
    if not has_permission(user.role, permission):
        raise PermissionDenied(permission)
