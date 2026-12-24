"""Synthetic data generation rules (SPEC §4.3)."""
import importlib.util
from collections import Counter, defaultdict
from itertools import permutations
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def data():
    spec = importlib.util.spec_from_file_location("gen", ROOT / "scripts/bigquery/01_create_datasets_and_sap_data.py")
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    return gen.generate_all()


def test_temporal_coverage_and_record_type(data):
    fechas = [v["erdat"] for v in data["ventas"]]
    assert min(fechas) == "2025-01-01" and max(fechas) == "2027-12-31"
    for v in data["ventas"]:
        assert v["tipo_registro"] == ("REAL" if v["erdat"] <= "2026-12-16" else "SIMULADO_PLAN")


def test_no_shipments_or_inventory_after_cutoff(data):
    assert max(e["fecha_salida"] for e in data["entregas"]) <= "2026-12-16"
    assert max(m["fecha_corte"] for m in data["mard"]) == "2026-12-16"


def test_vkorg_channel_and_unit_consistency(data):
    mara = {p["matnr"]: p for p in data["mara"]}
    canal = {c["kunnr"]: c["canal_distribucion"] for c in data["kna1"]}
    expected = {"1000": ("B2C", "CJ"), "2000": ("B2B", "TON"), "3000": ("B2C", "CJ")}
    for v in data["ventas"]:
        c, u = expected[v["vkorg"]]
        assert canal[v["kunnr"]] == c and mara[v["matnr"]]["unidad_medida"] == u
        assert (mara[v["matnr"]]["marca"] in {"Pinalen", "Cloralen", "Lemi Shine", "Xtra-Pine"}) == (v["vkorg"] == "3000")


def test_deterministic(data):
    spec = importlib.util.spec_from_file_location("gen2", ROOT / "scripts/bigquery/01_create_datasets_and_sap_data.py")
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    again = gen.generate_all()
    assert again["ventas"][:500] == data["ventas"][:500] and len(again["ventas"]) == len(data["ventas"])


def test_seasonality_cloralex_peaks(data):
    mara = {p["matnr"]: p["marca"] for p in data["mara"]}
    by_month = defaultdict(float)
    for v in data["ventas"]:
        if mara[v["matnr"]] == "Cloralex" and v["erdat"].startswith("2025"):
            by_month[int(v["erdat"][5:7])] += v["cantidad"]
    peak = sum(by_month[m] for m in (5, 6, 7, 8)) / 4
    low = sum(by_month[m] for m in (1, 2, 3)) / 3
    assert peak > low * 1.25


def test_cross_sell_correlations_injected(data):
    """65% of orders with Cloralex include Pinol or Ensueño; Sodium Hypochlorite + Hydrochloric Acid in B2B."""
    mara = {p["matnr"]: p["marca"] for p in data["mara"]}
    orders = defaultdict(set)
    for v in data["ventas"]:
        if v["tipo_registro"] == "REAL":
            orders[(v["vkorg"], v["vbeln"])].add(v["matnr"])
    clx = [s for (vk, _), s in orders.items() if vk == "1000" and any(mara[m] == "Cloralex" for m in s)]
    with_pair = sum(1 for s in clx if any(mara[m] in ("Pinol", "Ensueño") for m in s))
    assert with_pair / len(clx) >= 0.6

    b2b = [s for (vk, _), s in orders.items() if vk == "2000"]
    total = len(b2b)
    c = Counter(m for s in b2b for m in s)
    joint = sum(1 for s in b2b if {"ALEN-QUI-001", "ALEN-QUI-002"} <= s)
    lift = joint * total / (c["ALEN-QUI-001"] * c["ALEN-QUI-002"])
    assert lift > 1.2


def test_churned_and_new_clients_exist(data):
    """Required for the churn model and for the short history cross-sell fallback."""
    last = {}
    for v in data["ventas"]:
        if v["tipo_registro"] == "REAL":
            last[v["kunnr"]] = max(last.get(v["kunnr"], ""), v["erdat"])
    assert sum(1 for d in last.values() if d < "2026-09-01") >= 5
    assert sum(1 for c in data["kna1"] if c["fecha_alta"] >= "2026-01-01") >= 5


def test_every_customer_city_has_coordinates(data):
    """SPEC §12 E8: cat_ciudades_geo covers all KNA1 cities, with consistent region and valid coordinates."""
    geo = {g["ciudad"]: g for g in data["ciudades_geo"]}
    assert len(geo) == len(data["ciudades_geo"])  # city is primary key
    for c in data["kna1"]:
        assert c["ciudad"] in geo, c["ciudad"]
        assert geo[c["ciudad"]]["region"] == c["region"]
    for g in geo.values():
        assert -90 <= g["latitud"] <= 90 and -180 <= g["longitud"] <= 180
        assert g["pais"] in {"MX", "US", "GT", "SV"}
