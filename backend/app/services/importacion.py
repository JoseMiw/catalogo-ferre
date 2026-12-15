"""Importación de productos: de una fila del archivo a la tabla producto.

preparar_producto no toca la base (se prueba con pytest); cargar_reglas y
guardar_productos sí la usan.
"""

from dataclasses import dataclass, field
from pathlib import Path

import psycopg

from app.services.clasificacion import (
    ReglaGrupo,
    asignar_grupo,
    cargar_reglas_grupos,
    detectar_marca,
)
from app.services.lectura import FilaProducto
from app.services.nombres import nombre_para_mostrar, quitar_proveedor
from app.services.normalizacion import normalizar_texto


@dataclass
class ReglasImportacion:
    """Todo lo que el importador carga una sola vez antes de recorrer las filas."""

    marcas: list[str] = field(default_factory=list)  # tabla marca
    grupos: list[ReglaGrupo] = field(default_factory=list)  # grupos.json
    abreviaturas: dict[str, str] = field(default_factory=dict)  # tabla sinonimo
    sinonimos: dict[str, str] = field(default_factory=dict)  # tabla sinonimo
    palabras_proveedor: list[str] = field(default_factory=list)  # .env


@dataclass
class ProductoPreparado:
    """Un producto listo para guardar. Grupo y marca van por nombre; el
    importador los convierte en grupo_id y marca_id."""

    codigo_taqini: str
    nombre_original: str
    nombre_mostrar: str
    categoria_origen: str | None
    grupo: str
    marca: str | None
    texto_normalizado: str


def _sin_repetidas(texto: str) -> str:
    """Quita las palabras repetidas, dejando cada una en su primera posición."""
    # dict.fromkeys crea un diccionario con las palabras como claves: las claves
    # no se repiten y conservan el orden en que aparecieron.
    return " ".join(dict.fromkeys(texto.split()))


def preparar_producto(
    fila: FilaProducto, reglas: ReglasImportacion
) -> ProductoPreparado:
    """Aplica en orden: proveedor fuera, marca, grupo, nombre y texto de búsqueda."""
    # 1. El proveedor sale primero, para que no llegue a ninguna columna.
    articulo = quitar_proveedor(fila.articulo, reglas.palabras_proveedor)

    # 2. Marca y grupo. Para el grupo valen abreviaturas y sinónimos
    #    ("EMPALME" se reconoce como "union").
    diccionario = {**reglas.abreviaturas, **reglas.sinonimos}
    marca = detectar_marca(articulo, reglas.marcas)
    grupo = asignar_grupo(fila.categoria, articulo, reglas.grupos, diccionario)

    # 3. Nombre para mostrar: solo abreviaturas, nunca sinónimos.
    nombre_mostrar = nombre_para_mostrar(
        articulo,
        codigo=fila.codigo,
        marca=marca,
        abreviaturas=reglas.abreviaturas,
    )

    # 4. Texto de búsqueda: nombre limpio + original, sin palabras repetidas.
    texto = normalizar_texto(f"{nombre_mostrar} {articulo}", diccionario)

    return ProductoPreparado(
        codigo_taqini=fila.codigo,
        nombre_original=articulo,
        nombre_mostrar=nombre_mostrar,
        categoria_origen=fila.categoria,
        grupo=grupo,
        marca=marca,
        texto_normalizado=_sin_repetidas(texto),
    )


# --- Base de datos -----------------------------------------------------------


def cargar_reglas(
    conexion: psycopg.Connection, ruta_grupos: Path, palabras_proveedor: list[str]
) -> ReglasImportacion:
    """Lee marcas y sinónimos de la base, y los grupos del JSON."""
    # Cada fila llega como tupla: (nombre,) -> se desempaca con "for (nombre,) in".
    marcas = [nombre for (nombre,) in conexion.execute("select nombre from marca")]

    abreviaturas: dict[str, str] = {}
    sinonimos: dict[str, str] = {}
    filas = conexion.execute("select termino, canonico, tipo from sinonimo")
    for termino, canonico, tipo in filas:
        destino = abreviaturas if tipo == "abreviatura" else sinonimos
        destino[termino] = canonico

    return ReglasImportacion(
        marcas=marcas,
        grupos=cargar_reglas_grupos(ruta_grupos),
        abreviaturas=abreviaturas,
        sinonimos=sinonimos,
        palabras_proveedor=palabras_proveedor,
    )


@dataclass
class ResumenGuardado:
    guardados: int
    nuevos: int


# %s son los huecos que psycopg llena con cada valor, de forma segura: nunca se
# pega texto dentro del SQL (eso evita la inyección SQL).
SQL_UPSERT = """
insert into producto (
    codigo_taqini, nombre_original, nombre_mostrar, categoria_origen,
    grupo_id, marca_id, texto_normalizado
)
values (%s, %s, %s, %s, %s, %s, %s)
on conflict (codigo_taqini) do update set
    nombre_original   = excluded.nombre_original,
    nombre_mostrar    = excluded.nombre_mostrar,
    categoria_origen  = excluded.categoria_origen,
    grupo_id          = excluded.grupo_id,
    marca_id          = excluded.marca_id,
    texto_normalizado = excluded.texto_normalizado,
    -- Si cambió el texto o el grupo (el modelo lee los dos), el embedding viejo
    -- ya no sirve: queda NULL y el script de IA lo vuelve a calcular.
    -- Si no cambió ninguno, se conserva.
    embedding = case
        when producto.texto_normalizado = excluded.texto_normalizado
         and producto.grupo_id = excluded.grupo_id
        then producto.embedding
    end
"""
# No se tocan codigo_sayge, imágenes, vitrina ni activo: el archivo no los trae.

SQL_CREAR_GRUPO = """
insert into grupo (nombre) values (%s)
on conflict (lower(nombre)) do nothing
"""


def _ids_por_nombre(conexion: psycopg.Connection, consulta: str) -> dict[str, int]:
    """{nombre en minúsculas: id} a partir de una consulta "select id, nombre"."""
    return {nombre.lower(): ident for ident, nombre in conexion.execute(consulta)}


def _contar_productos(conexion: psycopg.Connection) -> int:
    fila = conexion.execute("select count(*) from producto").fetchone()
    return fila[0] if fila else 0


def guardar_productos(
    conexion: psycopg.Connection, productos: list[ProductoPreparado]
) -> ResumenGuardado:
    """Crea o actualiza (upsert) los productos por codigo_taqini."""
    # 1. Los grupos que falten se crean (on conflict: si ya existe, nada).
    with conexion.cursor() as cursor:
        cursor.executemany(
            SQL_CREAR_GRUPO,
            [(grupo,) for grupo in sorted({p.grupo for p in productos})],
        )

    # 2. Nombres -> ids, para llenar grupo_id y marca_id.
    grupo_ids = _ids_por_nombre(conexion, "select id, nombre from grupo")
    marca_ids = _ids_por_nombre(conexion, "select id, nombre from marca")

    # 3. Upsert de todos los productos de una vez (executemany).
    antes = _contar_productos(conexion)
    valores = [
        (
            p.codigo_taqini,
            p.nombre_original,
            p.nombre_mostrar,
            p.categoria_origen,
            grupo_ids[p.grupo.lower()],
            marca_ids[p.marca.lower()] if p.marca else None,
            p.texto_normalizado,
        )
        for p in productos
    ]
    with conexion.cursor() as cursor:
        cursor.executemany(SQL_UPSERT, valores)
    despues = _contar_productos(conexion)

    return ResumenGuardado(guardados=len(productos), nuevos=despues - antes)
