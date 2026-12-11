"""Endpoints del administrador. Todos exigen haber iniciado sesión como admin."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.autenticacion import admin_actual

# prefix: todas las rutas de este archivo empiezan con /admin.
router = APIRouter(prefix="/admin", tags=["admin"])

# Poner "email: Admin" en un endpoint lo protege: FastAPI corre admin_actual
# antes, y si no es el admin responde 401/403 sin entrar al endpoint.
Admin = Annotated[str, Depends(admin_actual)]


class Yo(BaseModel):
    email: str


@router.get("/yo")
def yo(email: Admin) -> Yo:
    """Quién inició sesión. Sirve para comprobar que el login funciona."""
    return Yo(email=email)
