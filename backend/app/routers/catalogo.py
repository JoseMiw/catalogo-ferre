"""Endpoints para llenar los filtros de la pantalla."""

from typing import Annotated

import psycopg
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from app.db import obtener_conexion
from app.services.catalogo import listar_grupos, listar_marcas

router = APIRouter(tags=["catálogo"])

Conexion = Annotated[psycopg.Connection, Depends(obtener_conexion)]


class Grupo(BaseModel):
    id: int
    nombre: str
    imagen_url: str | None  # imagen genérica del grupo
    cantidad: int  # productos activos


class Marca(BaseModel):
    id: int
    nombre: str
    cantidad: int  # productos activos (del grupo, si se filtró)


@router.get("/grupos")
def grupos(conexion: Conexion) -> list[Grupo]:
    """Grupos con productos activos, con "Otros" al final."""
    return [Grupo(**fila) for fila in listar_grupos(conexion)]


@router.get("/marcas")
def marcas(
    conexion: Conexion,
    grupo_id: Annotated[
        int | None, Query(ge=1, description="Solo de este grupo")
    ] = None,
) -> list[Marca]:
    """Marcas con productos activos, en orden alfabético."""
    return [Marca(**fila) for fila in listar_marcas(conexion, grupo_id)]
