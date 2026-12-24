from pydantic import BaseModel


class MeResponse(BaseModel):
    email: str
    rol: str
    vkorgs_asignados: list[str]
    permisos: list[str]
