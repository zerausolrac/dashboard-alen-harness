"""Schema integrity without BigQuery (CLAUDE.md §2: no invented columns)."""
import re
from pathlib import Path

import pytest
import yaml

from rbac.tenant_scope import VKORG_CANAL

ROOT = Path(__file__).resolve().parents[2]
ONTOLOGY = yaml.safe_load((ROOT / "docs/okf/sap_bigquery_ontology.yaml").read_text(encoding="utf-8"))
MART_SQL = (ROOT / "scripts/bigquery/02_analytics_mart_views.sql").read_text(encoding="utf-8")
ML_SQL = (ROOT / "scripts/ml/02_train_bqml_models.sql").read_text(encoding="utf-8")
API_SQL = sorted((ROOT / "src/api/sql").glob("*.sql"))

SQL_WORDS = set("""
select from where and or not null is in unnest group by order limit as sum count distinct avg desc asc nulls last
between array_length date_add interval day true false case when then else end if on join left cross using
""".split())


def _ontology_columns() -> set[str]:
    cols: set[str] = set()
    for ent in ONTOLOGY["entities"].values():
        for key in ("columns", "dimensions", "metrics", "series_id"):
            cols.update(ent.get(key, []))
    return cols


def _objects() -> set[str]:
    return {e.get("table") or e.get("model") for e in ONTOLOGY["entities"].values()}


def _identifiers(sql: str) -> set[str]:
    sql = re.sub(r"--[^\n]*", " ", sql)
    sql = re.sub(r"`[^`]*`", " ", sql)
    sql = re.sub(r"'[^']*'", " ", sql)
    sql = re.sub(r"@\w+", " ", sql)
    aliases = set(re.findall(r"\bAS\s+(\w+)", sql, flags=re.I))
    words = {w.lower() for w in re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*\b", sql)}
    return words - SQL_WORDS - {a.lower() for a in aliases}


@pytest.mark.parametrize("path", API_SQL, ids=lambda p: p.name)
def test_api_sql_uses_only_ontology_columns(path):
    unknown = _identifiers(path.read_text(encoding="utf-8")) - _ontology_columns()
    assert not unknown, f"{path.name}: columns outside ontology: {sorted(unknown)}"


@pytest.mark.parametrize("path", API_SQL, ids=lambda p: p.name)
def test_api_sql_reads_only_mart_or_ml_objects(path):
    objs = set(re.findall(r"`([^`]+)`", path.read_text(encoding="utf-8")))
    assert objs, path.name
    for o in objs:
        assert o.split(".")[0] in ("alen_analytics_mart", "alen_ml_models"), f"{path.name} lee {o}"
        assert o in _objects(), f"{o} is not in the ontology"


def test_mart_and_ml_objects_are_created_by_scripts():
    created = set(re.findall(r"CREATE OR REPLACE (?:VIEW|MODEL) `([^`]+)`", MART_SQL + ML_SQL))
    expected = {o for o in _objects() if o.split(".")[0] in ("alen_analytics_mart", "alen_ml_models")}
    assert created == expected


def test_spec_view_and_model_names():
    """SPEC §5 and §6: exact names."""
    for name in ("vw_venta_diaria_b2b_b2c", "vw_cross_sell_afinidad", "vw_abastecimiento_inventario",
                 "vw_desempeno_rutas"):
        assert f"`alen_analytics_mart.{name}`" in MART_SQL
    for name in ("modelo_pronostico_demanda_arima", "modelo_marketing_propension_xgb",
                 "vw_prediccion_demanda_2027", "vw_marketing_ai_recomendaciones"):
        assert f"`alen_ml_models.{name}`" in ML_SQL
    assert "'ARIMA_PLUS'" in ML_SQL and "'BOOSTED_TREE_CLASSIFIER'" in ML_SQL


def test_every_mart_view_exposes_vkorg():
    for ent in ONTOLOGY["entities"].values():
        t = ent.get("table", "")
        if t.startswith("alen_analytics_mart.") or t.startswith("alen_ml_models.vw_"):
            assert "vkorg" in ent.get("dimensions", []) + ent.get("columns", []), t


def test_cross_sell_lift_rule():
    assert "WHERE lift > 1.2" in MART_SQL


def test_arima_trains_only_on_real_data():
    model = ML_SQL.split("modelo_pronostico_demanda_arima`", 1)[1].split(";", 1)[0]
    assert "tipo_registro = 'REAL'" in model and "DATE '2026-12-16'" in model


def test_ontology_vkorg_mapping_matches_rbac():
    assert {k: v["canal_distribucion"] for k, v in ONTOLOGY["enums"]["vkorg"].items()} == VKORG_CANAL


def test_fact_tables_partitioned_and_clustered():
    """Skill bq-analytics-architect: PARTITION BY and CLUSTER BY on facts (VBAK/VBAP, LIKP, MARD)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("gen", ROOT / "scripts/bigquery/01_create_datasets_and_sap_data.py")
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    schemas = gen._schemas()
    for ent in ("VBAK_VBAP", "LIKP_VTTK", "MARD"):
        o = ONTOLOGY["entities"][ent]
        _, part, cluster = schemas[o["table"]]
        assert part == o["partition_field"] and cluster == o["cluster_fields"], ent
    for table, (schema, _, _) in schemas.items():
        ent = next((e for e in ONTOLOGY["entities"].values() if e.get("table") == table), None)
        assert ent, f"{table} is not in the ontology"
        assert [f.name for f in schema] == ent["columns"], table
