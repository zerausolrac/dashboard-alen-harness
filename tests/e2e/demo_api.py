"""DEMO API for e2e / visual inspection. NOT for production.

Runs the real API (RBAC, tenant guard, schemas) but replaces BigQuery with an
in-memory runner approximating mart views in Python over the synthetic generator.
Forecasting and marketing are demo approximations (not live BQML).

    python -m tests.e2e.demo_api      # http://127.0.0.1:8000, tokens tok-owner / tok-viewer ...
"""
from __future__ import annotations

import importlib.util
import math
from collections import defaultdict
from datetime import date, timedelta
from itertools import permutations
from pathlib import Path

from api.config import Settings
from api.deps import Container
from api.main import create_app
from rbac.audit import LoggingAuditSink
from rbac.identity import InMemoryUserDirectory, StaticTokenVerifier
from tests import sample_rows
from tests.conftest import TOKENS, USERS
from tests.fakes import FakeRunner, FakeStorage

ROOT = Path(__file__).resolve().parents[2]


def _load_generator():
    spec = importlib.util.spec_from_file_location("gen", ROOT / "scripts/bigquery/01_create_datasets_and_sap_data.py")
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    return gen.generate_all()


def build_responses() -> dict:
    d = _load_generator()
    mara = {p["matnr"]: p for p in d["mara"]}
    kna1 = {c["kunnr"]: c for c in d["kna1"]}
    t001w = {w["werks"]: w for w in d["t001w"]}

    # vw_venta_diaria_b2b_b2c
    venta = defaultdict(lambda: [0.0, 0.0, 0.0])
    for v in d["ventas"]:
        p, c = mara[v["matnr"]], kna1[v["kunnr"]]
        key = (v["erdat"], c["canal_distribucion"], v["vkorg"], p["marca"], p["unidad_medida"], c["region"], v["tipo_registro"])
        acc = venta[key]
        acc[0] += v["importe_neto_mxn"]
        acc[1] += v["cantidad"]
        acc[2] += v["importe_neto_mxn"] - v["cantidad"] * p["costo_estandar_mxn"]

    def _match(k, p):
        fecha, canal, vk, marca, unidad, region, tipo = k
        return (vk in p["vkorgs"] and str(p["start_date"]) <= fecha <= str(p["end_date"])
                and p["canal"] in (None, canal) and p["marca"] in (None, marca) and p["region"] in (None, region))

    def sales_series(p):
        out = defaultdict(lambda: [0.0, 0.0, 0.0])
        for k, (vn, vol, mg) in venta.items():
            if _match(k, p):
                a = out[(k[0], k[1], k[4], k[6])]
                a[0] += vn; a[1] += vol; a[2] += mg
        return [{"fecha": f, "canal_distribucion": c, "unidad_medida": u, "tipo_registro": t,
                 "venta_neta_mxn": a[0], "volumen_total": a[1], "margen_bruto_mxn": a[2]}
                for (f, c, u, t), a in sorted(out.items())]

    def sales_total(p):
        return [{"venta_neta_mxn": sum(a[0] for k, a in venta.items() if _match(k, p)) or None}]

    # vw_desempeno_rutas
    vk_by_vbeln = {v["vbeln"]: v["vkorg"] for v in d["ventas"]}

    def routes(p):
        out = defaultdict(lambda: defaultdict(float))
        for e in d["entregas"]:
            region = t001w[e["werks_origen"]]["region"]
            mes = e["fecha_salida"][:7] + "-01"
            if (vk_by_vbeln[e["vbeln"]] not in p["vkorgs"] or p["canal"] not in (None, e["canal"])
                    or p["region"] not in (None, region) or (p["mes"] and str(p["mes"]) != mes)):
                continue
            a = out[(e["ruta_id"], e["canal"], region)]
            a["total_embarques"] += 1
            closed = e["estatus_entrega"] != "EN_RUTA"
            a["embarques_cerrados"] += closed
            a["embarques_a_tiempo"] += e["estatus_entrega"] == "ENTREGADO_A_TIEMPO"
            a["costo_total_flete_mxn"] += e["costo_flete_mxn"]
            a["ocupacion_ponderada"] += e["ocupacion_vehiculo_pct"]
            a["incidencias_count"] += e["estatus_entrega"] == "INCIDENCIA"
        return [{"ruta_id": r, "canal": c, "region": reg, **a} for (r, c, reg), a in sorted(out.items())]

    # vw_entregas_geo (SPEC §12 E8)
    geo = {g["ciudad"]: g for g in d["ciudades_geo"]}

    def deliveries_map(p):
        out = defaultdict(lambda: defaultdict(float))
        for e in d["entregas"]:
            w = t001w[e["werks_origen"]]
            mes = e["fecha_salida"][:7] + "-01"
            if (vk_by_vbeln[e["vbeln"]] not in p["vkorgs"] or p["canal"] not in (None, e["canal"])
                    or p["region"] not in (None, w["region"]) or (p["mes"] and str(p["mes"]) != mes)):
                continue
            a = out[(e["werks_origen"], kna1[e["kunnr_destino"]]["ciudad"])]
            a["total_embarques"] += 1
            a["embarques_cerrados"] += e["estatus_entrega"] != "EN_RUTA"
            a["embarques_a_tiempo"] += e["estatus_entrega"] == "ENTREGADO_A_TIEMPO"
            a["en_ruta"] += e["estatus_entrega"] == "EN_RUTA"
            a["incidencias_count"] += e["estatus_entrega"] == "INCIDENCIA"
            a["costo_total_flete_mxn"] += e["costo_flete_mxn"]
        rows = []
        for (werks, ciudad), a in sorted(out.items()):
            w, g = t001w[werks], geo[ciudad]
            rows.append({"werks_origen": werks, "nombre_centro": w["nombre_centro"], "tipo_centro": w["tipo_centro"],
                         "latitud_origen": w["latitud"], "longitud_origen": w["longitud"], "ciudad": ciudad,
                         "region_destino": g["region"], "pais": g["pais"], "latitud_destino": g["latitud"],
                         "longitud_destino": g["longitud"], **a})
        return rows

    # vw_abastecimiento_inventario (último corte)
    corte = max(m["fecha_corte"] for m in d["mard"])
    desde = (date.fromisoformat(corte) - timedelta(days=29)).isoformat()
    dem = defaultdict(float)
    mat_vk = {}
    for v in d["ventas"]:
        mat_vk[v["matnr"]] = v["vkorg"]
        if v["tipo_registro"] == "REAL" and desde <= v["erdat"] <= corte:
            dem[(v["werks"], v["matnr"])] += v["cantidad"] / 30
    inv_rows = []
    for m in d["mard"]:
        if m["fecha_corte"] != corte:
            continue
        p, w = mara[m["matnr"]], t001w[m["werks"]]
        vd = round(dem.get((m["werks"], m["matnr"]), 0.0), 2)
        doh = round(m["stock_libre_utilizacion"] / vd, 1) if vd else None
        if m["stock_libre_utilizacion"] <= 0 or (doh is not None and doh < m["lead_time_dias"]):
            est = "CRITICO_QUIEBRE"
        elif m["stock_libre_utilizacion"] <= m["punto_reorden"]:
            est = "BAJO_REORDEN"
        elif doh is None or doh > 60:
            est = "SOBRESTOCK"
        else:
            est = "OPTIMO"
        inv_rows.append({
            **m, "nombre_centro": w["nombre_centro"], "tipo_centro": w["tipo_centro"], "region": w["region"],
            "vkorg": mat_vk[m["matnr"]], "canal_distribucion": "B2B" if p["linea_negocio"] == "INDUSTRIAL_B2B" else "B2C",
            "maktx": p["maktx"], "marca": p["marca"], "linea_negocio": p["linea_negocio"], "unidad_medida": p["unidad_medida"],
            "venta_diaria_promedio": vd, "dias_inventario_disponible": doh, "estatus_abasto": est,
            "deficit_estimado": round(max(0.0, vd * (m["lead_time_dias"] + 7) - m["stock_libre_utilizacion"] - m["stock_en_transito"]), 2),
        })

    def inventory(p):
        return [r for r in inv_rows if r["vkorg"] in p["vkorgs"] and p["werks"] in (None, r["werks"])
                and p["estatus_abasto"] in (None, r["estatus_abasto"]) and p["linea_negocio"] in (None, r["linea_negocio"])]

    # vw_cross_sell_afinidad
    orders = defaultdict(set)
    for v in d["ventas"]:
        if v["tipo_registro"] == "REAL":
            orders[(v["vkorg"], kna1[v["kunnr"]]["canal_distribucion"], v["vbeln"])].add(v["matnr"])
    pairs_rows = []
    groups = defaultdict(list)
    for (vk, canal, _), s in orders.items():
        groups[(vk, canal)].append(s)
    for (vk, canal), baskets in groups.items():
        total = len(baskets)
        cnt = defaultdict(int)
        joint = defaultdict(int)
        for s in baskets:
            for m in s:
                cnt[m] += 1
            for a, b in permutations(s, 2):
                joint[(a, b)] += 1
        for (a, b), n in joint.items():
            lift = n * total / (cnt[a] * cnt[b])
            if lift > 1.2:
                pairs_rows.append({"vkorg": vk, "canal_distribucion": canal, "producto_a": a, "producto_a_desc": mara[a]["maktx"],
                                   "marca_a": mara[a]["marca"], "producto_b": b, "producto_b_desc": mara[b]["maktx"],
                                   "marca_b": mara[b]["marca"], "frecuencia_conjunta": n,
                                   "soporte_pct": round(100 * n / total, 4), "confianza_pct": round(100 * n / cnt[a], 4),
                                   "lift": round(lift, 4)})

    def cross_pairs(p):
        rows = [r for r in pairs_rows if r["vkorg"] in p["vkorgs"] and r["canal_distribucion"] == p["canal"]
                and r["lift"] >= p["min_lift"] and p["marca_base"] in (None, r["marca_a"])]
        rows.sort(key=lambda r: (-r["lift"], -r["frecuencia_conjunta"]))
        return rows[: p["limit"]]

    # pronóstico demo: estacional ingenuo (mismo día del año previo) ± 20%
    def forecast_history(p):
        out = defaultdict(float)
        for k, (_, vol, _) in venta.items():
            fecha, canal, vk, marca, _, _, tipo = k
            if tipo == "REAL" and vk in p["vkorgs"] and canal == p["canal"] and p["marca"] in (None, marca):
                out[fecha] += vol
        return [{"fecha": f, "volumen_total": v} for f, v in sorted(out.items())]

    def forecast_values(p):
        hist = {r["fecha"]: r["volumen_total"] for r in forecast_history(p)}
        if not hist:
            return []
        start = p["fecha_corte"]
        rows = []
        for i in range(1, p["horizonte_dias"] + 1):
            f = start + timedelta(days=i)
            window = [hist.get((f - timedelta(days=365 + j)).isoformat(), 0.0) for j in range(-3, 4)]
            base = sum(window) / len(window) * 1.05
            spread = 0.2 * base * math.sqrt(i / 30)
            rows.append({"fecha": f.isoformat(), "forecast_value": base, "prediction_interval_lower_bound": base - spread,
                         "prediction_interval_upper_bound": base + spread, "series": 2 if p["marca"] is None else 1})
        return rows

    resp = sample_rows.default_responses()
    resp.update({
        "sales_daily_series": sales_series, "sales_daily_total": sales_total, "routes": routes,
        "deliveries_map": deliveries_map,
        "inventory": inventory, "cross_sell_pairs": cross_pairs, "forecast_history": forecast_history,
        "forecast_values": forecast_values,
    })
    return resp


def demo_app():
    settings = Settings(app_env="development", auth_mode="static", static_tokens_file="-", export_bucket="alen-demo")
    container = Container(settings=settings, verifier=StaticTokenVerifier(TOKENS),
                          directory=InMemoryUserDirectory(list(USERS.values())), audit=LoggingAuditSink(),
                          runner=FakeRunner(responses=build_responses()), storage=FakeStorage())
    return create_app(container)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(demo_app(), host="127.0.0.1", port=8000, log_level="warning")
