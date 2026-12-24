"""Shared contract types (SPEC §7)."""
from enum import Enum

from pydantic import BaseModel


class CanalFiltro(str, Enum):
    ALL = "ALL"
    B2C = "B2C"
    B2B = "B2B"


class Canal(str, Enum):
    B2C = "B2C"
    B2B = "B2B"


class Riesgo(str, Enum):
    ALTO = "ALTO"
    MEDIO = "MEDIO"
    BAJO = "BAJO"


class LineaNegocio(str, Enum):
    CONSUMO_B2C = "CONSUMO_B2C"
    INDUSTRIAL_B2B = "INDUSTRIAL_B2B"


class EstatusAbasto(str, Enum):
    CRITICO_QUIEBRE = "CRITICO_QUIEBRE"
    BAJO_REORDEN = "BAJO_REORDEN"
    OPTIMO = "OPTIMO"
    SOBRESTOCK = "SOBRESTOCK"


class Region(str, Enum):
    NORTE = "Norte"
    OCCIDENTE = "Occidente"
    CENTRO = "Centro"
    SURESTE = "Sureste"
    EXPORTACION = "Exportación"


class Alcance(BaseModel):
    """Sales organizations actually queried (UI transparency)."""
    vkorgs: list[str]
