"""Conexión a PostgreSQL (Supabase).

- conectar(): una conexión suelta, para los scripts (se corren una vez).
- Pool: la API abre unas pocas conexiones al arrancar y las presta a cada
  petición, en vez de abrir y cerrar una por búsqueda (abrir cuesta ~0.6 s).
"""

import os
from collections.abc import Iterator

import psycopg
from psycopg_pool import ConnectionPool

# Pocas conexiones: el plan gratis de Supabase limita cuántas puede haber a la
# vez, y en una ferretería no hay cientos de búsquedas por segundo.
POOL_MINIMO = 1
POOL_MAXIMO = 4

# El pool de la API. None hasta que se llama a abrir_pool() al arrancar.
_pool: ConnectionPool | None = None


def _leer_url() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError(
            "Falta DATABASE_URL. Copia .env.example como .env y complétalo."
        )
    return url


def conectar() -> psycopg.Connection:
    """Abre una conexión con la dirección de la variable de entorno DATABASE_URL.

    Usada con "with conectar() as conexion:", al salir del bloque se confirman
    los cambios (commit) o, si hubo un error, se deshacen todos (rollback).
    """
    return psycopg.connect(_leer_url())


def abrir_pool() -> None:
    """Abre el pool. Se llama una vez, al encender la API."""
    global _pool  # "global": cambia la variable del módulo, no una local
    _pool = ConnectionPool(
        _leer_url(),
        min_size=POOL_MINIMO,
        max_size=POOL_MAXIMO,
        # Antes de prestar una conexión, comprueba que siga viva: Supabase
        # corta las que pasan mucho tiempo sin uso.
        check=ConnectionPool.check_connection,
        open=True,
    )
    _pool.wait()  # espera a que la primera conexión esté lista


def cerrar_pool() -> None:
    """Cierra todas las conexiones del pool. Se llama al apagar la API."""
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None


def obtener_conexion() -> Iterator[psycopg.Connection]:
    """Dependencia de FastAPI: presta una conexión del pool a cada petición.

    Lo que va antes del yield se ejecuta al llegar la petición; el endpoint usa la
    conexión; y al terminar la respuesta, el "with" la devuelve al pool (sin
    cerrarla), con commit o rollback como conectar().
    """
    if _pool is None:
        raise RuntimeError("El pool no está abierto: falta abrir_pool().")
    with _pool.connection() as conexion:
        yield conexion
