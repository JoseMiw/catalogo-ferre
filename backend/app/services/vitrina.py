"""Vitrina en la TV: qué productos pasan y en qué orden.

La selección se guarda en producto.en_vitrina y producto.orden_vitrina
(migración 001). Siempre se reemplaza completa: así nunca quedan órdenes
repetidos ni huecos.
"""

from typing import Any

import psycopg
from psycopg.rows import dict_row

MAXIMO = 50  # RF-12: entre 20 y 50 (el mínimo solo se avisa en el panel)

SQL_LISTAR = """
select
    p.id,
    coalesce(p.codigo_sayge, p.codigo_taqini) as codigo,
    p.nombre_mostrar as nombre,
    coalesce(p.imagen_url, g.imagen_generica_url) as imagen_url,  -- la grande
    g.nombre as grupo,
    m.nombre as marca
from producto p
join grupo g on g.id = p.grupo_id
left join marca m on m.id = p.marca_id
where p.en_vitrina and p.activo
order by p.orden_vitrina, p.id
"""

# unnest(...) with ordinality: convierte la lista de ids en filas y numera cada
# una según su posición (1, 2, 3...). Ese número es el orden en la vitrina.
SQL_MARCAR = """
update producto p
set en_vitrina = true, orden_vitrina = v.orden, actualizado_en = now()
from unnest(%s::bigint[]) with ordinality as v(id, orden)
where p.id = v.id
"""

SQL_QUITAR_TODOS = """
update producto
set en_vitrina = false, orden_vitrina = null, actualizado_en = now()
where en_vitrina or orden_vitrina is not null
"""


class VitrinaInvalida(ValueError):
    """La lista no se puede guardar. El mensaje es para el admin."""


def listar_vitrina(conexion: psycopg.Connection) -> list[dict[str, Any]]:
    with conexion.cursor(row_factory=dict_row) as cursor:
        cursor.execute(SQL_LISTAR)
        return cursor.fetchall()


def validar_ids(ids: list[int]) -> None:
    """Revisa la lista antes de tocar la base (lógica pura, fácil de probar)."""
    if len(ids) > MAXIMO:
        raise VitrinaInvalida(f"La vitrina admite hasta {MAXIMO} productos.")
    if len(set(ids)) != len(ids):
        raise VitrinaInvalida("Hay productos repetidos en la vitrina.")


def guardar_vitrina(conexion: psycopg.Connection, ids: list[int]) -> None:
    """Reemplaza la vitrina por estos productos, en este orden."""
    validar_ids(ids)
    if ids:
        filas = conexion.execute(
            "select id from producto where id = any(%s)", (ids,)
        ).fetchall()
        faltan = set(ids) - {fila[0] for fila in filas}
        if faltan:
            raise VitrinaInvalida(f"No existen los productos: {sorted(faltan)}.")
    # Las dos órdenes van en la misma transacción: si algo falla, no queda la
    # vitrina a medias (todo o nada).
    conexion.execute(SQL_QUITAR_TODOS)
    if ids:
        conexion.execute(SQL_MARCAR, (ids,))
    conexion.commit()
