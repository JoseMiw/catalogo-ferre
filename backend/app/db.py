"""Conexión a PostgreSQL (Supabase)."""

import os
from collections.abc import Iterator

import psycopg


def conectar() -> psycopg.Connection:
    """Abre una conexión con la dirección de la variable de entorno DATABASE_URL.

    Usada con "with conectar() as conexion:", al salir del bloque se confirman
    los cambios (commit) o, si hubo un error, se deshacen todos (rollback).
    """
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError(
            "Falta DATABASE_URL. Copia .env.example como .env y complétalo."
        )
    return psycopg.connect(url)


def obtener_conexion() -> Iterator[psycopg.Connection]:
    """Dependencia de FastAPI: una conexión por petición.

    Lo que va antes del yield se ejecuta al llegar la petición; el endpoint usa la
    conexión; y al terminar la respuesta, el "with" la cierra.
    """
    with conectar() as conexion:
        yield conexion
