"""SPEC §10 Phase 4: figures from alen_sap_raw = vw_venta_diaria_b2b_b2c. Requires real BigQuery.

    GCP_PROJECT_ID=... pytest -m bigquery tests/data/test_bq_integrity.py
"""
import os

import pytest

pytestmark = pytest.mark.bigquery

SQL = """
WITH raw AS (
  SELECT vkorg, EXTRACT(YEAR FROM erdat) AS anio, SUM(importe_neto_mxn) AS venta, SUM(cantidad) AS volumen
  FROM `alen_sap_raw.sap_vbak_vbap_ventas` GROUP BY 1, 2
), mart AS (
  SELECT vkorg, anio, SUM(venta_neta_mxn) AS venta, SUM(volumen_total) AS volumen
  FROM `alen_analytics_mart.vw_venta_diaria_b2b_b2c` GROUP BY 1, 2
)
SELECT r.vkorg, r.anio, r.venta AS venta_raw, m.venta AS venta_mart, r.volumen AS vol_raw, m.volumen AS vol_mart
FROM raw r FULL JOIN mart m USING (vkorg, anio)
WHERE r.venta IS DISTINCT FROM m.venta OR r.volumen IS DISTINCT FROM m.volumen
"""


@pytest.fixture(scope="module")
def client():
    project = os.getenv("GCP_PROJECT_ID")
    if not project:
        pytest.skip("GCP_PROJECT_ID not defined")
    from google.cloud import bigquery
    return bigquery.Client(project=project)


def test_raw_vs_mart_totals_match(client):
    diffs = list(client.query(SQL).result())
    assert diffs == [], f"Raw vs mart differences: {[dict(d) for d in diffs]}"


def test_views_expose_both_channels(client):
    rows = list(client.query(
        "SELECT DISTINCT canal_distribucion FROM `alen_analytics_mart.vw_venta_diaria_b2b_b2c`").result())
    assert {r[0] for r in rows} == {"B2B", "B2C"}


def test_entregas_geo_matches_raw_deliveries(client):
    """SPEC §12 E8: vw_entregas_geo does not lose or duplicate shipments (cities without coordinates, joins)."""
    row = list(client.query("""
        SELECT (SELECT COUNT(DISTINCT tknum) FROM `alen_sap_raw.sap_likp_rutas_distribucion`) AS raw,
               (SELECT SUM(total_embarques) FROM `alen_analytics_mart.vw_entregas_geo`) AS geo,
               (SELECT SUM(total_embarques) FROM `alen_analytics_mart.vw_desempeno_rutas`) AS rutas""").result())[0]
    assert row["raw"] == row["geo"] == row["rutas"]
