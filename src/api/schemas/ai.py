from datetime import date

from pydantic import BaseModel

from api.schemas.common import Alcance

SKU_EN_MADURACION = "SKU en maduración — sin pronóstico ML"


class HistoricoPoint(BaseModel):
    fecha: date
    valor: float


class ForecastPoint(BaseModel):
    fecha: date
    valor: float | None   # nunca se sustituye un vacío por 0 (SPEC §8)
    min_ic: float | None
    max_ic: float | None


class DemandForecastResponse(BaseModel):
    historico: list[HistoricoPoint]
    pronostico: list[ForecastPoint]
    estado_modelo: str            # OK | SKU_EN_MADURACION
    mensaje: str | None = None
    unidad_medida: str            # CJ | TON
    intervalos_agregados: bool    # True si se sumaron varias series (intervalo aproximado)
    alcance: Alcance


class Segmento(BaseModel):
    riesgo: str
    subcanal: str
    canal_distribucion: str
    clientes: int
    churn_risk_promedio: float | None
    valor_monetario_trimestral_mxn: float


class ClienteAccionable(BaseModel):
    kunnr: str
    name1: str
    vkorg: str
    canal_distribucion: str
    subcanal: str
    region: str
    dias_ultima_compra: int | None
    frecuencia_trimestral: int
    valor_monetario_trimestral_mxn: float
    diversidad_marcas: int
    churn_risk_score: float | None
    riesgo: str
    next_best_brand: str | None
    propension_compra_cruzada: float | None
    origen_recomendacion: str


class MarketingInsightsResponse(BaseModel):
    segmentos: list[Segmento]
    clientes_accionables: list[ClienteAccionable]
    alcance: Alcance
