from datetime import date
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from api.schemas.common import CanalFiltro, EstatusAbasto, LineaNegocio, Region


class VistaExport(str, Enum):
    venta_diaria = "venta_diaria"
    cross_sell = "cross_sell"
    abastecimiento = "abastecimiento"
    rutas = "rutas"


class ExportFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")

    canal: CanalFiltro = CanalFiltro.ALL
    vkorg: str | None = None
    marca: str | None = Field(default=None, max_length=60)
    region: Region | None = None
    start_date: date | None = None
    end_date: date | None = None
    werks: str | None = Field(default=None, max_length=40)
    estatus_abasto: EstatusAbasto | None = None
    linea_negocio: LineaNegocio | None = None
    month: str | None = Field(default=None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$")


class ExportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    vista: VistaExport
    filtros: ExportFilters = Field(default_factory=ExportFilters)
    formato: Literal["CSV"] = "CSV"

    @field_validator("filtros")
    @classmethod
    def _dates(cls, v: ExportFilters) -> ExportFilters:
        if v.start_date and v.end_date and v.start_date > v.end_date:
            raise ValueError("start_date debe ser <= end_date")
        return v


class ExportResponse(BaseModel):
    job_id: str
    status: Literal["queued", "running", "ready", "failed"]
    download_url: str | None = None
    archivos: list[str] = Field(default_factory=list)
    row_count: int | None = None
    mensaje: str | None = None
