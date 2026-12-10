"""Endpoint de búsqueda de productos."""

from typing import Annotated

import psycopg
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from app.db import obtener_conexion
from app.services.busqueda import buscar_hibrida

router = APIRouter(tags=["búsqueda"])


class ProductoResultado(BaseModel):
    """Lo que necesitan la tarjeta y el detalle: imágenes, código, nombre,
    grupo y marca. Sin otra llamada a la API para abrir el detalle."""

    id: int
    codigo: str
    nombre: str
    imagen_url: str | None  # miniatura, para la tarjeta
    imagen_grande_url: str | None  # grande, para el detalle con zoom
    grupo: str
    marca: str | None


class RespuestaBusqueda(BaseModel):
    consulta: str
    resultados: list[ProductoResultado]


@router.get("/buscar")
def buscar(
    q: Annotated[
        str, Query(min_length=1, max_length=100, description="Lo que pide el cliente")
    ],
    conexion: Annotated[psycopg.Connection, Depends(obtener_conexion)],
    limite: Annotated[int, Query(ge=1, le=50)] = 20,
    grupo_id: Annotated[
        int | None, Query(ge=1, description="Filtrar por grupo")
    ] = None,
    marca_id: Annotated[
        int | None, Query(ge=1, description="Filtrar por marca")
    ] = None,
) -> RespuestaBusqueda:
    """Busca productos por código, medidas, sinónimos, errores de tipeo o
    descripción ("para proteger las manos"): búsqueda híbrida texto + IA."""
    # Las columnas internas (es_codigo, parecido...) no salen en la respuesta:
    # ProductoResultado solo toma los campos que declara.
    resultado = buscar_hibrida(
        conexion, q, limite, grupo_id=grupo_id, marca_id=marca_id
    )
    return RespuestaBusqueda(
        consulta=resultado.consulta,
        resultados=[ProductoResultado(**fila) for fila in resultado.productos],
    )
