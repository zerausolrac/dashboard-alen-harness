"""
Dataset and SAP synthetic data generator (2025-2027) for Grupo AlEn in BigQuery.

Traceability: specs/SPEC.md §4 (schema and generation rules), §11 E4 (vkorg),
docs/okf/sap_bigquery_ontology.yaml (columns).

Usage:
    python scripts/bigquery/01_create_datasets_and_sap_data.py --dry-run   # generates and displays statistics
    GCP_PROJECT_ID=my-project python scripts/bigquery/01_create_datasets_and_sap_data.py

Deterministic: fixed seed, does not use global random.
"""
from __future__ import annotations

import argparse
import os
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

import numpy as np

PROJECT_ID = os.getenv("GCP_PROJECT_ID", "")
LOCATION = os.getenv("BQ_LOCATION", "US")
SEED = 20251216

START = date(2025, 1, 1)
CUTOFF_REAL = date(2026, 12, 16)  # REAL <= cutoff ; SIMULADO_PLAN > cutoff
END = date(2027, 12, 31)

DATASETS = ["alen_sap_raw", "alen_analytics_mart", "alen_ml_models", "alen_app_security"]

VKORG_B2C_MX, VKORG_B2B_MX, VKORG_EXPORT = "1000", "2000", "3000"

# ----------------------------------------------------------------------------- Catálogos
# (matnr, maktx, marca, linea_negocio, categoria, unidad, precio_lista, costo_estandar)
MARA = [
    ("ALEN-CLX-001", "Cloralex El Rendidor 2L (Caja 6)", "Cloralex", "CONSUMO_B2C", "Cloros", "CJ", 228.00, 131.00),
    ("ALEN-CLX-002", "Cloralex Mascotas 950ml (Caja 12)", "Cloralex", "CONSUMO_B2C", "Cloros", "CJ", 312.00, 182.00),
    ("ALEN-CLX-003", "Cloralex Sin Cloro 1L (Caja 12)", "Cloralex", "CONSUMO_B2C", "Cloros", "CJ", 336.00, 199.00),
    ("ALEN-PIN-001", "Pinol Original 1L (Caja 12)", "Pinol", "CONSUMO_B2C", "Limpiadores", "CJ", 348.00, 205.00),
    ("ALEN-PIN-002", "Pinol Aromas Lavanda 1L (Caja 12)", "Pinol", "CONSUMO_B2C", "Limpiadores", "CJ", 336.00, 198.00),
    ("ALEN-FLA-001", "Flash Multiusos Lavanda 1L (Caja 12)", "Flash", "CONSUMO_B2C", "Limpiadores", "CJ", 264.00, 152.00),
    ("ALEN-SUL-001", "Sultán Ácido Muriático 1L (Caja 12)", "Sultán", "CONSUMO_B2C", "Limpiadores", "CJ", 360.00, 214.00),
    ("ALEN-CLZ-001", "Cloraluz Blanqueador 1L (Caja 12)", "Cloraluz", "CONSUMO_B2C", "Cloros", "CJ", 216.00, 126.00),
    ("ALEN-MDY-001", "Microdyn Desinfectante 15ml (Caja 24)", "Microdyn", "CONSUMO_B2C", "Desinfectantes", "CJ", 696.00, 352.00),
    ("ALEN-ENS-001", "Ensueño Max Primavera 850ml (Caja 12)", "Ensueño", "CONSUMO_B2C", "Suavizantes", "CJ", 372.00, 219.00),
    ("ALEN-ENS-002", "Ensueño Bebé 850ml (Caja 12)", "Ensueño", "CONSUMO_B2C", "Suavizantes", "CJ", 384.00, 226.00),
    ("ALEN-CTX-001", "Citrex Lavatrastes Limón 750ml (Caja 12)", "Citrex", "CONSUMO_B2C", "Lavatrastes", "CJ", 330.00, 191.00),
    ("ALEN-BLT-001", "Blancatel Cloro 1L (Caja 12)", "Blancatel", "CONSUMO_B2C", "Cloros", "CJ", 192.00, 113.00),
    ("ALEN-BLT-002", "Blancatel Detergente en Polvo 1kg (Caja 10)", "Blancatel", "CONSUMO_B2C", "Detergentes", "CJ", 350.00, 214.00),
    ("ALEN-BLT-003", "Blancatel Jabón en Barra 350g (Caja 25)", "Blancatel", "CONSUMO_B2C", "Detergentes", "CJ", 425.00, 262.00),
    # Exportación (vkorg 3000)
    ("ALEN-EXP-PNL-001", "Pinalen Original Multi-Purpose 28oz (Case 12)", "Pinalen", "CONSUMO_B2C", "Limpiadores", "CJ", 610.00, 341.00),
    ("ALEN-EXP-CLN-001", "Cloralen Bleach 1gal (Case 6)", "Cloralen", "CONSUMO_B2C", "Cloros", "CJ", 540.00, 309.00),
    ("ALEN-EXP-LMS-001", "Lemi Shine Dish Booster 12oz (Case 12)", "Lemi Shine", "CONSUMO_B2C", "Lavatrastes", "CJ", 780.00, 433.00),
    ("ALEN-EXP-XTP-001", "Xtra-Pine Cleaner 40oz (Case 12)", "Xtra-Pine", "CONSUMO_B2C", "Limpiadores", "CJ", 560.00, 322.00),
    # Industrial B2B (vkorg 2000)
    ("ALEN-QUI-001", "Hipoclorito de Sodio 13% Granel", "Químicos", "INDUSTRIAL_B2B", "Químicos Básicos", "TON", 4800.00, 3100.00),
    ("ALEN-QUI-002", "Ácido Clorhídrico 32% Granel", "Químicos", "INDUSTRIAL_B2B", "Químicos Básicos", "TON", 3900.00, 2550.00),
    ("ALEN-QUI-003", "Hidróxido de Sodio 50% Granel", "Químicos", "INDUSTRIAL_B2B", "Químicos Básicos", "TON", 8200.00, 5600.00),
    ("ALEN-QUI-004", "Antideslizante Industrial", "Químicos", "INDUSTRIAL_B2B", "Químicos Básicos", "TON", 11500.00, 7400.00),
    ("ALEN-RES-001", "Hojuela de PET Grado Alimenticio", "Resinas", "INDUSTRIAL_B2B", "Resinas PET", "TON", 18500.00, 13200.00),
    ("ALEN-RES-002", "Pellet de PEAD Alta Densidad", "Resinas", "INDUSTRIAL_B2B", "Resinas Poliolefinas", "TON", 21000.00, 15400.00),
    ("ALEN-RES-003", "Pellet de Polipropileno", "Resinas", "INDUSTRIAL_B2B", "Resinas Poliolefinas", "TON", 20500.00, 15100.00),
    ("ALEN-RES-004", "Preformas PET 600ml", "Resinas", "INDUSTRIAL_B2B", "Resinas PET", "TON", 27500.00, 19800.00),
    ("ALEN-RES-005", "Tapas PEAD 28mm", "Resinas", "INDUSTRIAL_B2B", "Resinas Poliolefinas", "TON", 31000.00, 22300.00),
    ("ALEN-RES-006", "Aceite de Pino Industrial", "Resinas", "INDUSTRIAL_B2B", "Naturales de Pino", "TON", 71000.00, 48000.00),
    ("ALEN-RES-007", "Brea de Pino", "Resinas", "INDUSTRIAL_B2B", "Naturales de Pino", "TON", 39000.00, 27500.00),
]
EXPORT_BRANDS = {"Pinalen", "Cloralen", "Lemi Shine", "Xtra-Pine"}

# (werks, nombre, tipo, region, capacidad_ton, lat, lon)
T001W = [
    ("PL01-STA-CATARINA", "Planta Santa Catarina (Matriz)", "PLANTA_PRODUCCION", "Norte", 1450.0, 25.6733, -100.4580),
    ("PL02-GUADALAJARA", "Planta Guadalajara", "PLANTA_PRODUCCION", "Occidente", 820.0, 20.6597, -103.3496),
    ("PL03-TOLUCA", "Planta Toluca", "PLANTA_PRODUCCION", "Centro", 980.0, 19.2826, -99.6557),
    ("PL04-VILLAHERMOSA", "Planta Villahermosa", "PLANTA_PRODUCCION", "Sureste", 540.0, 17.9895, -92.9475),
    ("CD01-NUEVO-LAREDO", "CEDIS Exportación Nuevo Laredo", "CEDIS", "Exportación", 300.0, 27.4779, -99.5160),
]
PLANT_BY_REGION = {
    "Norte": "PL01-STA-CATARINA", "Occidente": "PL02-GUADALAJARA", "Centro": "PL03-TOLUCA",
    "Sureste": "PL04-VILLAHERMOSA", "Exportación": "CD01-NUEVO-LAREDO",
}
CITIES = {
    "Norte": ["Monterrey", "Saltillo", "Chihuahua", "Torreón"],
    "Occidente": ["Guadalajara", "León", "Morelia", "Aguascalientes"],
    "Centro": ["Ciudad de México", "Toluca", "Puebla", "Querétaro"],
    "Sureste": ["Villahermosa", "Mérida", "Veracruz", "Cancún"],
    "Exportación": ["Houston", "Los Ángeles", "Guatemala", "San Salvador"],
}
# Coordinates for each city in CITIES (SPEC §12 E8 · alen_sap_raw.cat_ciudades_geo). (city, country, lat, lon)
CIUDADES_GEO = [
    ("Monterrey", "MX", 25.6866, -100.3161), ("Saltillo", "MX", 25.4232, -101.0053),
    ("Chihuahua", "MX", 28.6353, -106.0889), ("Torreón", "MX", 25.5428, -103.4068),
    ("Guadalajara", "MX", 20.6597, -103.3496), ("León", "MX", 21.1250, -101.6860),
    ("Morelia", "MX", 19.7060, -101.1950), ("Aguascalientes", "MX", 21.8853, -102.2916),
    ("Ciudad de México", "MX", 19.4326, -99.1332), ("Toluca", "MX", 19.2826, -99.6557),
    ("Puebla", "MX", 19.0414, -98.2063), ("Querétaro", "MX", 20.5888, -100.3899),
    ("Villahermosa", "MX", 17.9895, -92.9475), ("Mérida", "MX", 20.9674, -89.5926),
    ("Veracruz", "MX", 19.1738, -96.1342), ("Cancún", "MX", 21.1619, -86.8515),
    ("Houston", "US", 29.7604, -95.3698), ("Los Ángeles", "US", 34.0522, -118.2437),
    ("Guatemala", "GT", 14.6349, -90.5069), ("San Salvador", "SV", 13.6929, -89.2182),
]
REGION_CODE = {"Norte": "NTE", "Occidente": "OCC", "Centro": "CTR", "Sureste": "SUR", "Exportación": "EXP"}
DOMESTIC_REGIONS = ["Norte", "Occidente", "Centro", "Sureste"]


def _season_b2c(d: date, marca: str) -> float:
    """Cloralex/Pinol rainy season peaks (May–Aug) and year-end (Nov–Dec), SPEC §4.3."""
    m = d.month
    peak_brands = {"Cloralex", "Pinol", "Cloralen", "Pinalen"}
    if marca in peak_brands:
        if 5 <= m <= 8:
            return 1.35
        if m >= 11:
            return 1.25
        return 0.9
    return 1.1 if (5 <= m <= 8 or m >= 11) else 0.97


def _growth(d: date, b2b: bool) -> float:
    months = (d.year - 2025) * 12 + d.month - 1
    return (1.006 ** months) if b2b else (1.004 ** months)  # ~7.4%/año B2B, ~4.9%/año B2C


# ----------------------------------------------------------------------------- Maestros
def build_mara() -> list[dict]:
    cols = ["matnr", "maktx", "marca", "linea_negocio", "categoria", "unidad_medida", "precio_lista_mxn", "costo_estandar_mxn"]
    return [dict(zip(cols, r)) for r in MARA]


def build_t001w() -> list[dict]:
    cols = ["werks", "nombre_centro", "tipo_centro", "region", "capacidad_diaria_ton", "latitud", "longitud"]
    return [dict(zip(cols, r)) for r in T001W]


def build_ciudades_geo() -> list[dict]:
    region_de = {c: r for r, cs in CITIES.items() for c in cs}
    return [{"ciudad": c, "region": region_de[c], "pais": pais, "latitud": lat, "longitud": lon}
            for c, pais, lat, lon in CIUDADES_GEO]


def build_kna1(rng: np.random.Generator) -> tuple[list[dict], dict[str, dict]]:
    """Customers + simulation metadata (vkorg, purchase frequency, churn date)."""
    clientes, meta = [], {}
    b2c_sub = ["Autoservicio", "Canal Tradicional", "E-Commerce"]
    b2c_sub_p = [0.45, 0.45, 0.10]
    n = 0

    def add(canal, subcanal, region, vkorg, interval_days, nombre_base):
        nonlocal n
        n += 1
        kunnr = f"{n + 100000:010d}"
        ciudad = CITIES[region][int(rng.integers(0, len(CITIES[region])))]
        if canal == "B2B":
            ruta = f"RUT-B2B-{'TANQUE' if subcanal == 'Tratamiento Aguas' else 'TOLVA'}-{int(rng.integers(1, 4)):02d}"
        else:
            ruta = f"RUT-{REGION_CODE[region]}-{int(rng.integers(1, 4)):02d}"
        alta = START + timedelta(days=int(rng.integers(-900, 0)))
        is_new = rng.random() < 0.08  # clientes nuevos en 2026 (historial corto)
        if is_new:
            alta = date(2026, 1, 1) + timedelta(days=int(rng.integers(0, 300)))
        churn_date = None
        if rng.random() < 0.15:
            churn_date = date(2025, 9, 1) + timedelta(days=int(rng.integers(0, 450)))
        clientes.append({
            "kunnr": kunnr,
            "name1": f"{nombre_base} {ciudad} {n:03d}",
            "canal_distribucion": canal,
            "subcanal": subcanal,
            "region": region,
            "ciudad": ciudad,
            "ruta_asignada": ruta,
            "limite_credito_mxn": float(round(rng.uniform(250_000, 2_500_000) if canal == "B2C" else rng.uniform(2_000_000, 25_000_000), 2)),
            "fecha_alta": alta.isoformat(),
        })
        meta[kunnr] = {
            "vkorg": vkorg, "canal": canal, "subcanal": subcanal, "region": region, "ruta": ruta,
            "interval": interval_days, "alta": max(alta, START), "churn": churn_date,
            "profile": "agua" if subcanal == "Tratamiento Aguas" else ("plastico" if subcanal == "Industria Plástica" else None),
        }

    names = {"Autoservicio": "Autoservicios", "Canal Tradicional": "Abarrotera", "E-Commerce": "Tienda en Línea"}
    for _ in range(140):
        region = DOMESTIC_REGIONS[int(rng.integers(0, 4))]
        sub = str(rng.choice(b2c_sub, p=b2c_sub_p))
        add("B2C", sub, region, VKORG_B2C_MX, float(rng.uniform(3, 9)), names[sub])
    for _ in range(30):
        region = DOMESTIC_REGIONS[int(rng.integers(0, 4))]
        sub = "Tratamiento Aguas" if rng.random() < 0.45 else "Industria Plástica"
        base = "Aguas y Saneamiento" if sub == "Tratamiento Aguas" else "Plásticos y Envases"
        add("B2B", sub, region, VKORG_B2B_MX, float(rng.uniform(6, 15)), base)
    for _ in range(20):
        sub = "Autoservicio" if rng.random() < 0.6 else "Canal Tradicional"
        add("B2C", sub, "Exportación", VKORG_EXPORT, float(rng.uniform(8, 18)), "Distribuidora Hispana")
    return clientes, meta


# ----------------------------------------------------------------------------- Transacciones
def _basket_b2c(rng, subcanal: str, export: bool, by_brand: dict[str, list[str]]) -> list[str]:
    """B2C market basket with injected correlations (SPEC §4.3)."""
    pick = lambda marca: by_brand[marca][int(rng.integers(0, len(by_brand[marca])))]  # noqa: E731
    items: list[str] = []
    if export:
        brands = ["Pinalen", "Cloralen", "Lemi Shine", "Xtra-Pine"]
        for b in brands:
            if rng.random() < 0.45:
                items.append(pick(b))
        if "ALEN-EXP-CLN-001" in items and rng.random() < 0.6:
            items.append(pick("Pinalen"))
        return list(dict.fromkeys(items)) or [pick(brands[int(rng.integers(0, 4))])]

    if rng.random() < 0.55:
        items.append(pick("Cloralex"))
        if rng.random() < 0.65:  # 65% de pedidos con Cloralex incluyen Pinol o Ensueño
            items.append(pick("Pinol" if rng.random() < 0.6 else "Ensueño"))
            if rng.random() < 0.3:
                items.append(pick("Ensueño"))
    if subcanal == "Autoservicio" and rng.random() < 0.4:  # Citrex + Microdyn en autoservicios
        items.append(pick("Citrex"))
        if rng.random() < 0.7:
            items.append(pick("Microdyn"))
    others = ["Flash", "Sultán", "Cloraluz", "Blancatel", "Citrex", "Pinol", "Ensueño"]
    for _ in range(int(rng.integers(0, 3))):
        items.append(pick(others[int(rng.integers(0, len(others)))]))
    if not items:
        items.append(pick(others[int(rng.integers(0, len(others)))]))
    return list(dict.fromkeys(items))


def _basket_b2b(rng, profile: str) -> list[str]:
    items: list[str] = []
    if profile == "agua":
        items.append("ALEN-QUI-001")
        if rng.random() < 0.6:  # Hipoclorito + Ácido Clorhídrico
            items.append("ALEN-QUI-002")
        if rng.random() < 0.25:
            items.append("ALEN-QUI-003")
        if rng.random() < 0.08:
            items.append("ALEN-QUI-004")
    else:
        resinas = ["ALEN-RES-001", "ALEN-RES-002", "ALEN-RES-003", "ALEN-RES-004", "ALEN-RES-005"]
        k = int(rng.integers(1, 3))
        items.extend(rng.choice(resinas, size=k, replace=False).tolist())
        if rng.random() < 0.12:
            items.append(["ALEN-RES-006", "ALEN-RES-007"][int(rng.integers(0, 2))])
    return items


def generate_sales_and_logistics(mara: list[dict], meta: dict[str, dict], rng: np.random.Generator):
    prod = {p["matnr"]: p for p in mara}
    by_brand: dict[str, list[str]] = defaultdict(list)
    for p in mara:
        by_brand[p["marca"]].append(p["matnr"])

    ventas, entregas = [], []
    vbeln_seq, tknum_seq = 100_000_000, 800_000_000
    kunnrs = sorted(meta)
    d = START
    while d <= END:
        for kunnr in kunnrs:
            m = meta[kunnr]
            if d < m["alta"] or (m["churn"] and d >= m["churn"]):
                continue
            b2b = m["canal"] == "B2B"
            p_order = 1.0 / m["interval"]
            if d.weekday() == 6:
                p_order *= 0.3
            if rng.random() >= p_order:
                continue

            vbeln_seq += 1
            vbeln = f"{vbeln_seq:010d}"
            items = _basket_b2b(rng, m["profile"]) if b2b else _basket_b2c(
                rng, m["subcanal"], m["vkorg"] == VKORG_EXPORT, by_brand)
            werks = PLANT_BY_REGION[m["region"]]
            if b2b and m["profile"] == "plastico":
                werks = "PL01-STA-CATARINA" if m["region"] in ("Norte", "Occidente") else "PL03-TOLUCA"
            tipo = "REAL" if d <= CUTOFF_REAL else "SIMULADO_PLAN"
            for i, matnr in enumerate(items, start=1):
                p = prod[matnr]
                factor = _growth(d, b2b) * (1.0 if b2b else _season_b2c(d, p["marca"]))
                if b2b:
                    base = rng.uniform(8, 40) if m["profile"] == "agua" else rng.uniform(4, 22)
                elif m["vkorg"] == VKORG_EXPORT:
                    base = rng.uniform(150, 600)
                else:
                    base = {"Autoservicio": rng.uniform(60, 320), "Canal Tradicional": rng.uniform(10, 80),
                            "E-Commerce": rng.uniform(5, 40)}[m["subcanal"]]
                cantidad = round(max(0.5 if b2b else 1, base * factor), 2 if b2b else 0)
                bruto = cantidad * p["precio_lista_mxn"]
                desc = round(bruto * float(rng.uniform(0, 0.08)), 2)
                ventas.append({
                    "vbeln": vbeln, "posnr": f"{i * 10:06d}", "erdat": d.isoformat(), "vkorg": m["vkorg"],
                    "kunnr": kunnr, "werks": werks, "matnr": matnr, "cantidad": float(cantidad),
                    "importe_neto_mxn": round(bruto - desc, 2), "descuento_mxn": desc, "tipo_registro": tipo,
                })

            salida = d + timedelta(days=int(rng.integers(0, 3)))
            if salida > CUTOFF_REAL:
                continue  # sin embarques para el plan 2027
            transito = int(rng.integers(4, 9)) if m["vkorg"] == VKORG_EXPORT else int(rng.integers(2, 6) if b2b else rng.integers(1, 4))
            estimada = salida + timedelta(days=transito)
            r = rng.random()
            if estimada > CUTOFF_REAL and r < 0.9:
                estatus, real = "EN_RUTA", None
            elif r < 0.05:
                estatus = "INCIDENCIA"
                real = None if rng.random() < 0.5 else estimada + timedelta(days=int(rng.integers(2, 6)))
            elif r < 0.16:
                estatus, real = "ENTREGADO_RETRASO", estimada + timedelta(days=int(rng.integers(1, 4)))
            else:
                estatus, real = "ENTREGADO_A_TIEMPO", estimada - timedelta(days=int(rng.integers(0, 2)))
            if real and real > CUTOFF_REAL:
                estatus, real = "EN_RUTA", None
            tknum_seq += 1
            entregas.append({
                "tknum": f"{tknum_seq:010d}", "vbeln": vbeln, "fecha_salida": salida.isoformat(),
                "fecha_entrega_estimada": estimada.isoformat(),
                "fecha_entrega_real": real.isoformat() if real else None,
                "ruta_id": m["ruta"], "werks_origen": werks, "kunnr_destino": kunnr, "canal": m["canal"],
                "estatus_entrega": estatus,
                "costo_flete_mxn": round(float(rng.uniform(9_000, 38_000) if b2b else rng.uniform(1_800, 9_500))
                                         * (2.4 if m["vkorg"] == VKORG_EXPORT else 1.0), 2),
                "ocupacion_vehiculo_pct": round(float(rng.uniform(62, 99) if b2b else rng.uniform(48, 97)), 2),
            })
        d += timedelta(days=1)
    return ventas, entregas


def generate_inventory(mara: list[dict], ventas: list[dict], rng: np.random.Generator) -> list[dict]:
    """Daily MARD snapshot (2025-01-01 -> cutoff) per plant x material supplied by that plant."""
    real_days = (CUTOFF_REAL - START).days + 1
    demand: dict[tuple[str, str], float] = defaultdict(float)
    for v in ventas:
        if v["tipo_registro"] == "REAL":
            demand[(v["werks"], v["matnr"])] += v["cantidad"]
    b2b = {p["matnr"] for p in mara if p["linea_negocio"] == "INDUSTRIAL_B2B"}
    rows = []
    for (werks, matnr), total in sorted(demand.items()):
        daily = total / real_days
        lead = int(rng.integers(7, 22)) if matnr in b2b else int(rng.integers(3, 13))
        reorden = round(daily * (lead + 5), 2)
        doh = float(rng.uniform(12, 40))
        risky = rng.random() < 0.18  # algunos SKU con riesgo de quiebre al corte
        d = START
        while d <= CUTOFF_REAL:
            doh = float(np.clip(doh + rng.normal(0, 2.2), 0, 75))
            if risky and (CUTOFF_REAL - d).days < 25:
                doh = max(0.0, doh - 1.4)
            if doh < 4 and not risky:
                doh += float(rng.uniform(15, 30))  # reabasto
            rows.append({
                "fecha_corte": d.isoformat(), "werks": werks, "matnr": matnr,
                "stock_libre_utilizacion": round(daily * doh, 2),
                "stock_en_transito": round(daily * float(rng.uniform(0, 6)), 2),
                "punto_reorden": reorden, "lead_time_dias": lead,
            })
            d += timedelta(days=1)
    return rows


def build_security_seed() -> dict[str, list[dict]]:
    now = datetime.now(timezone.utc).isoformat()
    tenants = [
        {"vkorg": VKORG_B2C_MX, "descripcion": "México Consumo", "canal_distribucion": "B2C"},
        {"vkorg": VKORG_B2B_MX, "descripcion": "México Industrial", "canal_distribucion": "B2B"},
        {"vkorg": VKORG_EXPORT, "descripcion": "Exportación USA / Centroamérica", "canal_distribucion": "B2C"},
    ]
    users = [
        ("owner@grupoalen.example", "Owner", []),  # Owner: todas las vkorg
        ("admin@grupoalen.example", "Admin", ["1000", "2000", "3000"]),
        ("analyst@grupoalen.example", "Analyst", ["1000", "2000"]),
        ("viewer.b2c@grupoalen.example", "Viewer", ["1000"]),
        ("viewer.b2b@grupoalen.example", "Viewer", ["2000"]),
    ]
    return {
        "tenants": tenants,
        "usuarios": [{"email": e, "rol": r, "activo": True, "creado_en": now} for e, r, _ in users],
        "usuario_vkorg": [{"email": e, "vkorg": v} for e, _, vs in users for v in vs],
    }


# ----------------------------------------------------------------------------- BigQuery
def _schemas():
    from google.cloud import bigquery as bq
    F = bq.SchemaField
    S, N, I, D, FL, B, T = "STRING", "NUMERIC", "INT64", "DATE", "FLOAT64", "BOOL", "TIMESTAMP"
    R = "REQUIRED"
    return {
        "alen_sap_raw.sap_mara_productos": ([F("matnr", S, R), F("maktx", S, R), F("marca", S, R), F("linea_negocio", S, R),
                                             F("categoria", S, R), F("unidad_medida", S, R), F("precio_lista_mxn", N),
                                             F("costo_estandar_mxn", N)], None, None),
        "alen_sap_raw.sap_t001w_fabricas_cedis": ([F("werks", S, R), F("nombre_centro", S, R), F("tipo_centro", S, R),
                                                   F("region", S, R), F("capacidad_diaria_ton", N), F("latitud", FL),
                                                   F("longitud", FL)], None, None),
        "alen_sap_raw.sap_kna1_clientes": ([F("kunnr", S, R), F("name1", S, R), F("canal_distribucion", S, R), F("subcanal", S, R),
                                            F("region", S, R), F("ciudad", S, R), F("ruta_asignada", S, R),
                                            F("limite_credito_mxn", N), F("fecha_alta", D)], None, None),
        "alen_sap_raw.cat_ciudades_geo": ([F("ciudad", S, R), F("region", S, R), F("pais", S, R), F("latitud", FL, R),
                                           F("longitud", FL, R)], None, None),
        "alen_sap_raw.sap_mard_abastecimiento": ([F("fecha_corte", D, R), F("werks", S, R), F("matnr", S, R),
                                                  F("stock_libre_utilizacion", N), F("stock_en_transito", N),
                                                  F("punto_reorden", N), F("lead_time_dias", I)],
                                                 "fecha_corte", ["werks", "matnr"]),
        "alen_sap_raw.sap_vbak_vbap_ventas": ([F("vbeln", S, R), F("posnr", S, R), F("erdat", D, R), F("vkorg", S, R),
                                               F("kunnr", S, R), F("werks", S, R), F("matnr", S, R), F("cantidad", N, R),
                                               F("importe_neto_mxn", N, R), F("descuento_mxn", N), F("tipo_registro", S, R)],
                                              "erdat", ["vkorg", "kunnr", "matnr"]),
        "alen_sap_raw.sap_likp_rutas_distribucion": ([F("tknum", S, R), F("vbeln", S, R), F("fecha_salida", D, R),
                                                      F("fecha_entrega_estimada", D, R), F("fecha_entrega_real", D),
                                                      F("ruta_id", S, R), F("werks_origen", S, R), F("kunnr_destino", S, R),
                                                      F("canal", S, R), F("estatus_entrega", S, R), F("costo_flete_mxn", N),
                                                      F("ocupacion_vehiculo_pct", N)],
                                                     "fecha_salida", ["canal", "ruta_id"]),
        "alen_app_security.tenants": ([F("vkorg", S, R), F("descripcion", S, R), F("canal_distribucion", S, R)], None, None),
        "alen_app_security.usuarios": ([F("email", S, R), F("rol", S, R), F("activo", B, R), F("creado_en", T)], None, None),
        "alen_app_security.usuario_vkorg": ([F("email", S, R), F("vkorg", S, R)], None, None),
        "alen_app_security.auditoria_accesos": ([F("ts", T, R), F("email", S), F("rol", S), F("metodo", S), F("endpoint", S),
                                                 F("permiso", S), F("vkorgs", S, "REPEATED"), F("resultado", S),
                                                 F("status_code", I)], "ts", ["email"]),
        "alen_app_security.export_jobs": ([F("job_id", S, R), F("email", S, R), F("vista", S, R), F("filtros_json", S),
                                           F("formato", S, R), F("status", S, R), F("row_count", I), F("bq_job_id", S),
                                           F("gcs_uri", S), F("creado_en", T, R), F("actualizado_en", T)], None, None),
    }


def ensure_datasets(client) -> None:
    from google.cloud import bigquery as bq
    for ds in DATASETS:
        dataset = bq.Dataset(f"{PROJECT_ID}.{ds}")
        dataset.location = LOCATION
        client.create_dataset(dataset, exists_ok=True)
        print(f"[OK] Dataset {PROJECT_ID}.{ds}")


def ensure_empty_table(client, table: str) -> None:
    """Operational tables (audit, exports): created, never truncated."""
    from google.cloud import bigquery as bq
    schema, part, cluster = _schemas()[table]
    t = bq.Table(f"{PROJECT_ID}.{table}", schema=schema)
    if part:
        t.time_partitioning = bq.TimePartitioning(field=part)
    if cluster:
        t.clustering_fields = cluster
    client.create_table(t, exists_ok=True)
    print(f"[OK] Tabla operativa {table}")


def load_rows(client, table: str, rows: list[dict]) -> None:
    from google.cloud import bigquery as bq
    schema, part, cluster = _schemas()[table]
    cfg = bq.LoadJobConfig(schema=schema, write_disposition="WRITE_TRUNCATE",
                           source_format=bq.SourceFormat.NEWLINE_DELIMITED_JSON)
    if part:
        cfg.time_partitioning = bq.TimePartitioning(field=part)
        cfg.range_partitioning = None
    if cluster:
        cfg.clustering_fields = cluster
    client.load_table_from_json(rows, f"{PROJECT_ID}.{table}", job_config=cfg).result()
    print(f"[OK] {table}: {len(rows):,} filas")


def generate_all():
    rng = np.random.default_rng(SEED)
    mara, t001w = build_mara(), build_t001w()
    kna1, meta = build_kna1(rng)
    ventas, entregas = generate_sales_and_logistics(mara, meta, rng)
    mard = generate_inventory(mara, ventas, rng)
    return {"mara": mara, "t001w": t001w, "ciudades_geo": build_ciudades_geo(), "kna1": kna1, "ventas": ventas, "entregas": entregas,
            "mard": mard, **build_security_seed()}


def print_stats(data: dict) -> None:
    for k, v in data.items():
        print(f"  {k:<14} {len(v):>9,} filas")
    real = [v for v in data["ventas"] if v["tipo_registro"] == "REAL"]
    print(f"  ventas REAL: {len(real):,}  | min erdat {min(v['erdat'] for v in data['ventas'])}"
          f"  max erdat {max(v['erdat'] for v in data['ventas'])}")
    by_vkorg = defaultdict(float)
    for v in real:
        by_vkorg[v["vkorg"]] += v["importe_neto_mxn"]
    for k in sorted(by_vkorg):
        print(f"  venta REAL vkorg {k}: {by_vkorg[k]:,.2f} MXN")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="Genera los datos y muestra estadísticas sin tocar BigQuery")
    args = ap.parse_args()

    data = generate_all()
    print_stats(data)
    if args.dry_run:
        return
    if not PROJECT_ID:
        raise SystemExit("Define GCP_PROJECT_ID")

    from google.cloud import bigquery
    client = bigquery.Client(project=PROJECT_ID, location=LOCATION)
    ensure_datasets(client)
    load_rows(client, "alen_sap_raw.sap_mara_productos", data["mara"])
    load_rows(client, "alen_sap_raw.sap_t001w_fabricas_cedis", data["t001w"])
    load_rows(client, "alen_sap_raw.sap_kna1_clientes", data["kna1"])
    load_rows(client, "alen_sap_raw.cat_ciudades_geo", data["ciudades_geo"])
    load_rows(client, "alen_sap_raw.sap_vbak_vbap_ventas", data["ventas"])
    load_rows(client, "alen_sap_raw.sap_likp_rutas_distribucion", data["entregas"])
    load_rows(client, "alen_sap_raw.sap_mard_abastecimiento", data["mard"])
    load_rows(client, "alen_app_security.tenants", data["tenants"])
    load_rows(client, "alen_app_security.usuarios", data["usuarios"])
    load_rows(client, "alen_app_security.usuario_vkorg", data["usuario_vkorg"])
    ensure_empty_table(client, "alen_app_security.auditoria_accesos")
    ensure_empty_table(client, "alen_app_security.export_jobs")


if __name__ == "__main__":
    main()
