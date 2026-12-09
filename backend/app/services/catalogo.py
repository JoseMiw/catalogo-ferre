"""Listas para los filtros de la pantalla: grupos y marcas con productos activos."""

from typing import Any

import psycopg
from psycopg.rows import dict_row

from app.services.clasificacion import GRUPO_POR_DEFECTO

# join (no left join): solo aparecen los grupos que tienen productos activos.
# "Otros" va al final: (lower(nombre) = 'otros') es false para el resto, y en
# orden ascendente false va antes que true.
SQL_GRUPOS = """
select g.id, g.nombre, g.imagen_generica_url as imagen_url, count(*) as cantidad
from grupo g
join producto p on p.grupo_id = g.id and p.activo
group by g.id
order by lower(g.nombre) = lower(%(otros)s), g.nombre
"""

SQL_MARCAS = """
select m.id, m.nombre, count(*) as cantidad
from marca m
join producto p on p.marca_id = m.id and p.activo
where (%(grupo_id)s::bigint is null or p.grupo_id = %(grupo_id)s::bigint)
group by m.id
order by m.nombre
"""


def listar_grupos(conexion: psycopg.Connection) -> list[dict[str, Any]]:
    with conexion.cursor(row_factory=dict_row) as cursor:
        cursor.execute(SQL_GRUPOS, {"otros": GRUPO_POR_DEFECTO})
        return cursor.fetchall()


def listar_marcas(
    conexion: psycopg.Connection, grupo_id: int | None = None
) -> list[dict[str, Any]]:
    """Marcas con productos activos; si se indica grupo, solo las de ese grupo."""
    with conexion.cursor(row_factory=dict_row) as cursor:
        cursor.execute(SQL_MARCAS, {"grupo_id": grupo_id})
        return cursor.fetchall()
