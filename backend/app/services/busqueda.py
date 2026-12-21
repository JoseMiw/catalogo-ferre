"""Búsqueda de productos.

- Por texto: full-text (palabras exactas) + trigramas (errores de tipeo).
  Decidido con los experimentos del paso 5.2.
- Semántica: embeddings (significado), para descripciones como
  "para proteger las manos".
- Por uso: la tabla uso dice qué buscar cuando describen para qué sirve
  ("destapar" -> desatorador).
- Híbrida: decide cuál usar y mezcla con Reciprocal Rank Fusion (RRF).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import psycopg
from psycopg.rows import dict_row

from app.services.embeddings import vector_a_texto, vectorizar
from app.services.normalizacion import normalizar_texto

# Parecido mínimo (word_similarity) para aceptar un producto sin todas las
# palabras exactas. 0.2 deja pasar "tuvo pbc" (0.25) -> tubos de PVC.
UMBRAL_PARECIDO = 0.2

# En la híbrida, parecido mínimo para que un producto de la búsqueda por texto
# (sin todas las palabras) entre a la mezcla. Más estricto que 0.2 para dejar
# pasar errores de tipeo ("candao" -> candado) pero no el ruido de palabras
# sueltas ("para ..."). Medido con scripts/evaluar_busqueda.py: 0.3 y 0.4
# empataron (28/30) y 0.5 bajó a 27/30; se eligió el más estricto del empate.
UMBRAL_TIPEO = 0.4

# Parecido mínimo (1 - distancia coseno) para aceptar un resultado semántico.
# La semántica siempre devuelve "lo más cercano", aunque la consulta no tenga
# sentido. Medido con el set de consultas: los aciertos de descripciones
# estuvieron entre 0.46 y 0.66; consultas sin sentido dieron 0.25-0.59
# ("asdfgh" 0.33, "pizza con queso" 0.25, "zapatillas nike" 0.59). Con 0.45 se
# conservan todos los aciertos y se corta la basura en 4 de 6 casos.
UMBRAL_SEMANTICO = 0.45

# Cuántos resultados se piden a cada búsqueda antes de mezclarlas.
CANDIDATOS = 30

# Si un uso lleva a varias cosas ("pintar" -> brocha, rodillo), cuántos productos
# de cada una salen antes de pasar a la siguiente.
MAXIMO_POR_COSA = 8

# Constante estándar de RRF: evita que el puesto 1 pese demasiado.
K_RRF = 60

# Los códigos se comparan sin los ceros de adelante: "13951" encuentra "013951"
# (Excel suele borrar ese 0 y el vendedor tampoco siempre lo escribe).
# ltrim(texto, '0') quita los ceros del inicio.

# %(nombre)s son huecos que psycopg llena con los valores del diccionario.
# 'spanish' debe coincidir con el índice de la migración 005.
SQL_BUSCAR = """
with c as (
    select %(texto)s::text as q,
           plainto_tsquery('spanish', %(texto)s::text) as tsq,
           nullif(ltrim(%(codigo)s::text, '0'), '') as codigo
)
select
    p.id,
    coalesce(p.codigo_sayge, p.codigo_taqini) as codigo,
    p.nombre_mostrar as nombre,
    coalesce(p.imagen_miniatura_url, g.imagen_generica_url) as imagen_url,
    coalesce(p.imagen_url, g.imagen_generica_url) as imagen_grande_url,
    g.nombre as grupo,
    m.nombre as marca,
    -- coalesce: codigo_sayge suele ser NULL, y NULL no es ni true ni false.
    (ltrim(p.codigo_taqini, '0') = c.codigo
        or coalesce(ltrim(p.codigo_sayge, '0') = c.codigo, false))
        as es_codigo,
    to_tsvector('spanish', p.texto_normalizado) @@ c.tsq as todas_palabras,
    extensions.word_similarity(c.q, p.texto_normalizado) as parecido
from producto p
join grupo g on g.id = p.grupo_id
left join marca m on m.id = p.marca_id
cross join c
where p.activo
  and (
        ltrim(p.codigo_taqini, '0') = c.codigo
     or ltrim(p.codigo_sayge, '0') = c.codigo
     or to_tsvector('spanish', p.texto_normalizado) @@ c.tsq
     or extensions.word_similarity(c.q, p.texto_normalizado) >= %(umbral)s
  )
  -- Filtros opcionales: si no se pasan (NULL), dejan pasar todo.
  and (%(grupo_id)s::bigint is null or p.grupo_id = %(grupo_id)s::bigint)
  and (%(marca_id)s::bigint is null or p.marca_id = %(marca_id)s::bigint)
order by
    -- 1. Código exacto primero.
    es_codigo desc,
    -- 2. Los que tienen todas las palabras (con la medida exacta).
    todas_palabras desc,
    -- 3. Los más parecidos; similarity desempata ("tubo 3/4" frente a "tubo 1").
    parecido desc,
    extensions.similarity(c.q, p.texto_normalizado) desc,
    p.id
limit %(limite)s
"""

# <=> es la distancia coseno de pgvector: 0 = mismo significado, 2 = opuesto.
# parecido = 1 - distancia, para leerlo como "más alto = más parecido".
SQL_SEMANTICA = """
select
    p.id,
    coalesce(p.codigo_sayge, p.codigo_taqini) as codigo,
    p.nombre_mostrar as nombre,
    coalesce(p.imagen_miniatura_url, g.imagen_generica_url) as imagen_url,
    coalesce(p.imagen_url, g.imagen_generica_url) as imagen_grande_url,
    g.nombre as grupo,
    m.nombre as marca,
    false as es_codigo,
    1 - (p.embedding <=> %(vector)s::extensions.vector) as parecido
from producto p
join grupo g on g.id = p.grupo_id
left join marca m on m.id = p.marca_id
where p.activo
  and p.embedding is not null
  and 1 - (p.embedding <=> %(vector)s::extensions.vector) >= %(umbral)s
  and (%(grupo_id)s::bigint is null or p.grupo_id = %(grupo_id)s::bigint)
  and (%(marca_id)s::bigint is null or p.marca_id = %(marca_id)s::bigint)
order by p.embedding <=> %(vector)s::extensions.vector, p.id
limit %(limite)s
"""

# Cuando la consulta describe un uso de la tabla uso ("para destapar el desagüe").
SQL_POR_USO = """
with coinciden as (
    select buscar, prioridad,
           -- rank() = 1 para la frase con más palabras: "pintar pared" le gana
           -- a "pintar". Si empatan, entran las dos.
           rank() over (
               order by cardinality(string_to_array(palabras, ' ')) desc
           ) as puesto
    from uso
    where to_tsvector('spanish', %(texto)s::text)
          @@ plainto_tsquery('spanish', palabras)
),
cosas as (
    select buscar, min(prioridad) as prioridad
    from coinciden
    where puesto = 1
    group by buscar
),
encontrados as (
    select p.id, c.prioridad,
           -- Numera los productos de cada cosa. Primero los que la nombran antes:
           -- "Rodillo 9..." y no "Bandeja para rodillo".
           row_number() over (
               partition by c.buscar
               order by
                   nullif(
                       strpos(p.texto_normalizado, split_part(c.buscar, ' ', 1)), 0
                   ) nulls last,
                   p.id
           ) as numero
    from cosas c
    join producto p
      on to_tsvector('spanish', p.texto_normalizado)
         @@ plainto_tsquery('spanish', c.buscar)
    where p.activo
      and (%(grupo_id)s::bigint is null or p.grupo_id = %(grupo_id)s::bigint)
      and (%(marca_id)s::bigint is null or p.marca_id = %(marca_id)s::bigint)
)
select
    p.id,
    coalesce(p.codigo_sayge, p.codigo_taqini) as codigo,
    p.nombre_mostrar as nombre,
    coalesce(p.imagen_miniatura_url, g.imagen_generica_url) as imagen_url,
    coalesce(p.imagen_url, g.imagen_generica_url) as imagen_grande_url,
    g.nombre as grupo,
    m.nombre as marca
from encontrados e
join producto p on p.id = e.id
join grupo g on g.id = p.grupo_id
left join marca m on m.id = p.marca_id
order by
    e.numero > %(maximo)s,  -- false va antes: los primeros 8 de cada cosa
    e.prioridad,
    e.numero,
    p.id
limit %(limite)s
"""


# ¿Algún producto activo de TODO el catálogo (sin filtros) tiene todas las
# palabras de la consulta, o ese código? Usa el índice de full-text (005).
SQL_NOMBRA_PRODUCTO = """
select exists (
    select 1
    from producto
    where activo
      and (
            ltrim(codigo_taqini, '0') = nullif(ltrim(%(codigo)s, '0'), '')
         or ltrim(codigo_sayge, '0') = nullif(ltrim(%(codigo)s, '0'), '')
         or to_tsvector('spanish', texto_normalizado)
            @@ plainto_tsquery('spanish', %(texto)s::text)
      )
)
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


def buscar_semantica(
    conexion: psycopg.Connection,
    consulta: str,
    limite: int,
    grupo_id: int | None = None,
    marca_id: int | None = None,
) -> ResultadoBusqueda:
    """Los productos de significado más parecido a la consulta.

    Solo devuelve los que tienen un parecido de al menos UMBRAL_SEMANTICO.
    """
    # La consulta va tal cual: el modelo entiende lenguaje natural.
    vector = vectorizar([consulta])[0]
    parametros = {
        "vector": vector_a_texto(vector),
        "umbral": UMBRAL_SEMANTICO,
        "limite": limite,
        "grupo_id": grupo_id,
        "marca_id": marca_id,
    }
    with conexion.cursor(row_factory=dict_row) as cursor:
        cursor.execute(SQL_SEMANTICA, parametros)
        productos = cursor.fetchall()
    return ResultadoBusqueda(consulta=consulta, productos=productos)


def buscar_por_uso(
    conexion: psycopg.Connection,
    texto: str,
    limite: int,
    grupo_id: int | None = None,
    marca_id: int | None = None,
) -> list[dict[str, Any]]:
    """Los productos que sirven para lo que describe el texto (ya normalizado).

    Lista vacía si ninguna frase de la tabla uso coincide.
    """
    parametros = {
        "texto": texto,
        "maximo": MAXIMO_POR_COSA,
        "limite": limite,
        "grupo_id": grupo_id,
        "marca_id": marca_id,
    }
    with conexion.cursor(row_factory=dict_row) as cursor:
        cursor.execute(SQL_POR_USO, parametros)
        return cursor.fetchall()


def fusionar_rrf(listas: list[list[int]], k: int = K_RRF) -> list[int]:
    """Junta varias listas de ids ordenadas con Reciprocal Rank Fusion.

    Cada id suma 1 / (k + puesto) por cada lista en la que aparece. Solo
    importan los puestos, no los puntajes de cada búsqueda.

    [[1, 2, 3], [3, 1]] -> [1, 3, 2]
    (1 suma 1/61 + 1/62; 3 suma 1/63 + 1/61; 2 suma solo 1/62)
    """
    puntajes: dict[int, float] = {}
    for lista in listas:
        for puesto, ident in enumerate(lista, start=1):
            puntajes[ident] = puntajes.get(ident, 0) + 1 / (k + puesto)
    # sorted es "estable": en un empate se respeta el orden en que se vieron
    # los ids, así que gana la primera lista (la de texto).
    return sorted(puntajes, key=lambda ident: puntajes[ident], reverse=True)


def ordenar_hibrido(
    texto: list[dict[str, Any]],
    semantica: list[dict[str, Any]],
    nombra_producto: bool,
    por_uso: Sequence[dict[str, Any]] = (),
) -> list[int]:
    """Decide el orden final de la búsqueda híbrida (ids de producto).

    nombra_producto: si algún producto de todo el catálogo (sin filtros) tiene
    todas las palabras de la consulta.
    por_uso: los productos que salen de la tabla uso (puede estar vacía).

    1. Si la consulta es un código exacto: solo ese producto. Un código no
       tiene "significado", la semántica solo metería ruido.
    2. Si la consulta nombra un producto que existe ("tubo 3/4"): solo la
       búsqueda por texto. Primero los que tienen todas las palabras y detrás
       los muy parecidos. La semántica no entra: con un filtro ("tubo 3/4" en
       Cerrajería) traería lo "menos malo" del grupo (candados).
    3. Si no (descripciones y errores de tipeo): RRF entre la semántica y los
       del texto muy parecidos ("candao forte"). Si la consulta describe un uso
       conocido ("para proteger las manos"), sus productos van delante.
    """
    por_codigo = [p["id"] for p in texto if p["es_codigo"]]
    if por_codigo:
        return por_codigo

    exactos = [p["id"] for p in texto if p["todas_palabras"]]
    parecidos = [
        p["id"]
        for p in texto
        if not p["todas_palabras"] and p["parecido"] >= UMBRAL_TIPEO
    ]
    if nombra_producto:
        return exactos + parecidos
    mezcla = fusionar_rrf([exactos + parecidos, [p["id"] for p in semantica]])
    # dict.fromkeys quita los repetidos y conserva el orden.
    return list(dict.fromkeys([p["id"] for p in por_uso] + mezcla))


def nombra_producto(conexion: psycopg.Connection, parametros: dict[str, Any]) -> bool:
    """¿La consulta nombra un producto de todo el catálogo, sin filtros?"""
    fila = conexion.execute(SQL_NOMBRA_PRODUCTO, parametros).fetchone()
    return bool(fila and fila[0])


def buscar_hibrida(
    conexion: psycopg.Connection,
    consulta: str,
    limite: int,
    grupo_id: int | None = None,
    marca_id: int | None = None,
) -> ResultadoBusqueda:
    """Búsqueda por texto + uso + semántica. El orden lo decide ordenar_hibrido."""
    texto = buscar_productos(conexion, consulta, CANDIDATOS, grupo_id, marca_id)

    if any(p["es_codigo"] for p in texto.productos):
        nombra = True
    elif grupo_id is None and marca_id is None:
        # Sin filtros, los resultados del texto ya son de todo el catálogo.
        nombra = any(p["todas_palabras"] for p in texto.productos)
    else:
        # Con filtros hay que preguntar por todo el catálogo: una consulta más.
        nombra = nombra_producto(
            conexion, {"texto": texto.consulta, "codigo": consulta.strip().upper()}
        )

    # Si la consulta nombra un producto, ni el uso ni la semántica hacen falta: se
    # ahorra el trabajo del modelo.
    por_uso: list[dict[str, Any]] = []
    semantica: list[dict[str, Any]] = []
    if not nombra:
        por_uso = buscar_por_uso(
            conexion, texto.consulta, CANDIDATOS, grupo_id, marca_id
        )
        semantica = buscar_semantica(
            conexion, consulta, CANDIDATOS, grupo_id, marca_id
        ).productos

    orden = ordenar_hibrido(texto.productos, semantica, nombra, por_uso)
    por_id = {p["id"]: p for p in por_uso + semantica + texto.productos}
    productos = [por_id[ident] for ident in orden[:limite]]
    return ResultadoBusqueda(consulta=texto.consulta, productos=productos)
