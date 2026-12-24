from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from api.config import Settings
from api.deps import Container
from api.main import create_app
from rbac.audit import InMemoryAuditSink
from rbac.identity import InMemoryUserDirectory, StaticTokenVerifier
from rbac.roles import Role
from rbac.tenant_scope import User
from tests import sample_rows
from tests.fakes import FakeRunner, FakeStorage

USERS = {
    "owner": User("owner@grupoalen.example", Role.OWNER, frozenset()),
    "admin": User("admin@grupoalen.example", Role.ADMIN, frozenset({"1000", "2000", "3000"})),
    "analyst": User("analyst@grupoalen.example", Role.ANALYST, frozenset({"1000", "2000"})),
    "viewer": User("viewer.b2c@grupoalen.example", Role.VIEWER, frozenset({"1000"})),
    "viewer_b2b": User("viewer.b2b@grupoalen.example", Role.VIEWER, frozenset({"2000"})),
}
TOKENS = {f"tok-{k}": u.email for k, u in USERS.items()}


def auth(who: str) -> dict[str, str]:
    return {"Authorization": f"Bearer tok-{who}"}


@pytest.fixture
def settings() -> Settings:
    return Settings(app_env="test", auth_mode="static", static_tokens_file="-", export_bucket="alen-exports-test")


@pytest.fixture
def runner() -> FakeRunner:
    return FakeRunner(responses=sample_rows.default_responses())


@pytest.fixture
def audit() -> InMemoryAuditSink:
    return InMemoryAuditSink()


@pytest.fixture
def container(settings, runner, audit) -> Container:
    return Container(settings=settings, verifier=StaticTokenVerifier(TOKENS),
                     directory=InMemoryUserDirectory(list(USERS.values())), audit=audit,
                     runner=runner, storage=FakeStorage())


@pytest.fixture
def client(container) -> TestClient:
    return TestClient(create_app(container))
