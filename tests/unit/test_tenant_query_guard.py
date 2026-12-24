import pytest

from api.core import tenant_query
from api.core.bigquery_client import QueryParam
from api.core.tenant_query import TENANT_PREDICATE, TenantGuardError, TenantQuery, load_sql
from rbac.tenant_scope import TenantScope
from tests.fakes import FakeRunner

SQL_FILES = sorted(p.stem for p in tenant_query.SQL_DIR.glob("*.sql"))


@pytest.mark.parametrize("name", SQL_FILES)
def test_every_api_sql_has_tenant_predicate(name):
    assert TENANT_PREDICATE in load_sql(name)


def test_sql_without_predicate_is_rejected(tmp_path, monkeypatch):
    (tmp_path / "bad.sql").write_text("SELECT 1 FROM `alen_analytics_mart.vw_venta_diaria_b2b_b2c`")
    monkeypatch.setattr(tenant_query, "SQL_DIR", tmp_path)
    load_sql.cache_clear()
    try:
        with pytest.raises(TenantGuardError):
            load_sql("bad")
    finally:
        load_sql.cache_clear()


def test_vkorgs_param_cannot_be_overridden():
    tq = TenantQuery(FakeRunner())
    with pytest.raises(TenantGuardError):
        tq.run("inventory", TenantScope(("1000",)), [QueryParam("vkorgs", "STRING", ["2000"], array=True)])


def test_empty_scope_is_rejected():
    with pytest.raises(TenantGuardError):
        TenantQuery(FakeRunner()).run("inventory", TenantScope(()), [])


def test_scope_is_injected_as_array_param():
    runner = FakeRunner()
    TenantQuery(runner).run("routes", TenantScope(("1000", "3000")),
                            [QueryParam("canal", "STRING", None), QueryParam("region", "STRING", None),
                             QueryParam("mes", "DATE", None)])
    assert runner.calls[0].params["vkorgs"] == ["1000", "3000"]
