"""Platform roles (SPEC §1 Target Users, §9)."""
from enum import Enum


class Role(str, Enum):
    OWNER = "Owner"      # Dirección General
    ADMIN = "Admin"      # Gerencia Comercial / Supply Chain
    ANALYST = "Analyst"  # Planeación de Demanda / Marketing AI
    VIEWER = "Viewer"    # Ejecutivo de Cuenta / Logística
