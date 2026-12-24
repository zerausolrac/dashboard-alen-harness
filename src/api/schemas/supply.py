from datetime import date

from pydantic import BaseModel

from api.schemas.common import Alcance


class InventoryItem(BaseModel):
    fecha_corte: date
    werks: str
    nombre_centro: str
    region: str
    vkorg: str
    matnr: str
    maktx: str
    marca: str
    linea_negocio: str
    unidad_medida: str
    stock_libre_utilizacion: float
    stock_en_transito: float
    punto_reorden: float
    lead_time_dias: int
    venta_diaria_promedio: float
    dias_inventario_disponible: float | None
    estatus_abasto: str
    deficit_estimado: float


class PlantSummary(BaseModel):
    werks: str
    nombre_centro: str
    tipo_centro: str
    region: str
    total_skus: int
    criticos: int
    bajo_reorden: int
    optimos: int
    sobrestock: int
    doh_promedio: float | None
    semaforo: str  # ROJO | AMARILLO | VERDE


class InventoryResponse(BaseModel):
    fecha_corte: date | None
    resumen_plantas: list[PlantSummary]
    alertas_quiebre: list[InventoryItem]
    alcance: Alcance
