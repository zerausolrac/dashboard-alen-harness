from pydantic import BaseModel

from api.schemas.common import Alcance


class OtifKpis(BaseModel):
    otif_pct: float | None
    total_embarques: int
    costo_promedio_flete: float | None
    ocupacion_promedio_pct: float | None
    incidencias_count: int


class RouteMetrics(BaseModel):
    ruta_id: str
    canal: str
    region: str
    total_embarques: int
    otif_pct: float | None
    costo_flete: float | None
    ocupacion: float | None
    incidencias: int


class RoutesResponse(BaseModel):
    kpis_otif: OtifKpis
    rutas: list[RouteMetrics]
    alcance: Alcance


# ---- SPEC §12 E8 · deliveries map
class MapPlant(BaseModel):
    werks: str
    nombre_centro: str
    tipo_centro: str
    latitud: float
    longitud: float
    total_embarques: int


class DeliveryFlow(BaseModel):
    werks_origen: str
    ciudad: str
    region_destino: str
    pais: str
    latitud: float
    longitud: float
    total_embarques: int
    otif_pct: float | None
    en_ruta: int
    incidencias: int
    costo_promedio_flete: float | None


class DeliveriesMapResponse(BaseModel):
    plantas: list[MapPlant]
    flujos: list[DeliveryFlow]
    alcance: Alcance
