from datetime import date

from pydantic import BaseModel

from api.schemas.common import Alcance


class Volumen(BaseModel):
    CJ: float = 0.0   # Cajas (B2C)
    TON: float = 0.0  # Toneladas (B2B)


class SalesKpis(BaseModel):
    venta_total: float
    volumen: Volumen
    margen_pct: float | None
    yoy_growth: float | None


class SalesPoint(BaseModel):
    fecha: date
    canal_distribucion: str
    unidad_medida: str
    tipo_registro: str  # REAL | SIMULADO_PLAN
    venta_neta_mxn: float
    volumen_total: float
    margen_bruto_mxn: float


class DailySalesResponse(BaseModel):
    kpis: SalesKpis
    series: list[SalesPoint]
    alcance: Alcance


class CrossSellPair(BaseModel):
    vkorg: str
    producto_a: str
    producto_a_desc: str
    marca_a: str
    producto_b: str
    producto_b_desc: str
    marca_b: str
    frecuencia: int
    soporte: float    # %
    confianza: float  # %
    lift: float


class CrossSellOpportunity(BaseModel):
    kunnr: str
    name1: str
    vkorg: str
    subcanal: str
    next_best_brand: str
    propension_compra_cruzada: float | None
    origen_recomendacion: str
    churn_risk_score: float | None


class CrossSellResponse(BaseModel):
    pairs: list[CrossSellPair]
    oportunidades: list[CrossSellOpportunity]
    fallback: str | None = None  # "TOP_SEGMENTO" si la marca base no tiene historial suficiente (DR-2)
    mensaje: str | None = None
    alcance: Alcance
