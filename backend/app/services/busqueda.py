"""Búsqueda de productos por texto: full-text (palabras exactas) + trigramas
(errores de tipeo). Decidido con los experimentos del paso 5.2.
"""

from dataclasses import dataclass
from typing import Any

import psycopg
from psycopg.rows import dict_row

from app.services.normalizacion import normalizar_texto

# Parecido mínimo (word_similarity) para aceptar un producto sin todas las
# palabras exactas. 0.2 deja pasar "tuvo pbc" (0.25) -> tubos de PVC.
UMBRAL_PARECIDO = 0.2

# %(nombre)s son huecos que psycopg llena con los valores del diccionario.
# 'spanish' debe coincidir con el índice de la migración 005.
SQL_BUSCAR = """
with c as (
    select %(texto)s::text as q,
           plainto_tsquery('spanish', %(texto)s::text) as tsq,
           %(codigo)s::text as codigo
)
select
    p.id,
    coalesce(p.codigo_sayge, p.codigo_taqini) as codigo,
    p.nombre_mostrar as nombre,
    coalesce(p.imagen_miniatura_url, g.imagen_generica_url) as imagen_url,
    g.nombre as grupo,
    m.nombre as marca
from producto p
join grupo g on g.id = p.grupo_id
left join marca m on m.id = p.marca_id
cross join c
where p.activo
  and (
        p.codigo_taqini = c.codigo
     or p.codigo_sayge = c.codigo
     or to_tsvector('spanish', p.texto_normalizado) @@ c.tsq
     or extensions.word_similarity(c.q, p.texto_normalizado) >= %(umbral)s
  )
  -- Filtros opcionales: si no se pasan (NULL), dejan pasar todo.
  and (%(grupo_id)s::bigint is null or p.grupo_id = %(grupo_id)s::bigint)
  and (%(marca_id)s::bigint is null or p.marca_id = %(marca_id)s::bigint)
order by
    -- 1. Código exacto primero. coalesce: codigo_sayge suele ser NULL y, en
    --    orden descendente, PostgreSQL pondría los NULL antes que los true.
    (p.codigo_taqini = c.codigo or coalesce(p.codigo_sayge = c.codigo, false)) desc,
    -- 2. Los que tienen todas las palabras (con la medida exacta).
    to_tsvector('spanish', p.texto_normalizado) @@ c.tsq desc,
    -- 3. Los más parecidos; similarity desempata ("tubo 3/4" frente a "tubo 1").
    extensions.word_similarity(c.q, p.texto_normalizado) desc,
    extensions.similarity(c.q, p.texto_normalizado) desc,
    p.id
limit %(limite)s
"""


@dataclass
class ResultadoBusqueda:
    consulta: str  # la consulta normalizada: lo que "entendió" la búsqueda
    productos: list[dict[str, Any]]  # una fila = un diccionario {columna: valor}


def preparar_parametros(
    consulta: str,
    diccionario: dict[str, str],
    limite: int,
    grupo_id: int | None = None,
    marca_id: int | None = None,
) -> dict[str, Any]:
    """Arma los valores para los huecos del SQL."""
    return {
        "texto": normalizar_texto(consulta, diccionario),
        # Los códigos no se normalizan: se comparan tal cual, en mayúsculas.
        "codigo": consulta.strip().upper(),
        "umbral": UMBRAL_PARECIDO,
        "limite": limite,
        "grupo_id": grupo_id,
        "marca_id": marca_id,
    }


def cargar_diccionario(conexion: psycopg.Connection) -> dict[str, str]:
    """Abreviaturas y sinónimos de la tabla sinonimo: {termino: canonico}."""
    filas = conexion.execute("select termino, canonico from sinonimo")
    return dict(filas.fetchall())


def buscar_productos(
    conexion: psycopg.Connection,
    consulta: str,
    limite: int,
    grupo_id: int | None = None,
    marca_id: int | None = None,
) -> ResultadoBusqueda:
    """Normaliza la consulta y devuelve los productos más relevantes, dentro
    del grupo y la marca indicados (si se indican)."""
    diccionario = cargar_diccionario(conexion)
    parametros = preparar_parametros(consulta, diccionario, limite, grupo_id, marca_id)
    # dict_row: cada fila llega como diccionario en vez de tupla.
    with conexion.cursor(row_factory=dict_row) as cursor:
        cursor.execute(SQL_BUSCAR, parametros)
        productos = cursor.fetchall()
    return ResultadoBusqueda(consulta=parametros["texto"], productos=productos)
