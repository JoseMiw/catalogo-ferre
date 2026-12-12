"""Vitrina pública: la página /vitrina de la TV la lee sin iniciar sesión.

Solo entrega lo mismo que ya muestra el catálogo: imagen, código y nombre.
"""

from typing import Annotated

import psycopg
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.db import obtener_conexion
from app.services.vitrina import listar_vitrina

router = APIRouter(tags=["vitrina"])

Conexion = Annotated[psycopg.Connection, Depends(obtener_conexion)]


class ProductoVitrina(BaseModel):
    id: int
    codigo: str
    nombre: str
    imagen_url: str | None  # la grande (o la genérica del grupo)
    grupo: str
    marca: str | None


@router.get("/vitrina")
def vitrina(conexion: Conexion) -> list[ProductoVitrina]:
    """Los productos de la vitrina, en el orden elegido por el admin."""
    return [ProductoVitrina(**fila) for fila in listar_vitrina(conexion)]
