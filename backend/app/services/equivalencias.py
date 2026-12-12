"""Equivalencias SAYGE: a cada producto (por su código Taqini) se le asigna el
código que usa el sistema del local. En pantalla se muestra el de SAYGE si
existe; si no, el de Taqini (eso ya lo hace la búsqueda con COALESCE).

El admin las carga de a pocos: descarga la plantilla, llena la columna
codigo_sayge con los que va encontrando y la sube. Las celdas vacías se ignoran
("todavía no lo busqué"): nunca borran un código ya cargado.
"""

import io
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

import psycopg
from openpyxl import Workbook
from openpyxl.styles import Font

from app.services.lectura import ErrorFila, celda_a_texto, leer_filas
from app.services.normalizacion import quitar_tildes

COLUMNAS = ("codigo_taqini", "nombre", "codigo_sayge")  # las de la plantilla
FILAS_PARA_BUSCAR_ENCABEZADO = 10


@dataclass
class Equivalencia:
    numero_fila: int
    codigo_taqini: str
    codigo_sayge: str


@dataclass
class LecturaEquivalencias:
    equivalencias: list[Equivalencia] = field(default_factory=list)
    errores: list[ErrorFila] = field(default_factory=list)
    sin_codigo: int = 0  # filas con codigo_sayge vacío (pendientes)


@dataclass
class ResumenEquivalencias:
    confirmado: bool
    nuevas: int  # el producto no tenía código SAYGE
    cambian: int  # tenía otro código SAYGE
    sin_cambio: int  # ya tenía ese mismo
    sin_codigo: int  # filas vacías en codigo_sayge: se ignoran
    errores: list[ErrorFila] = field(default_factory=list)


# --- Leer el archivo ---------------------------------------------------------


def _nombre_columna(valor: object) -> str:
    """ "Código SAYGE" -> "codigo_sayge": así sirven también encabezados a mano."""
    return quitar_tildes(celda_a_texto(valor).lower()).replace(" ", "_")


def _buscar_encabezado(filas: Sequence[Sequence[object]]) -> tuple[int, int, int]:
    """Índice de la fila de encabezados y posición de las dos columnas de código."""
    for indice, fila in enumerate(filas[:FILAS_PARA_BUSCAR_ENCABEZADO]):
        nombres = [_nombre_columna(valor) for valor in fila]
        if "codigo_taqini" in nombres and "codigo_sayge" in nombres:
            return indice, nombres.index("codigo_taqini"), nombres.index("codigo_sayge")
    raise ValueError(
        "No se encontró la fila de encabezados con codigo_taqini y codigo_sayge."
    )


def _texto(fila: Sequence[object], posicion: int) -> str:
    return celda_a_texto(fila[posicion]) if posicion < len(fila) else ""


def leer_equivalencias(ruta: Path) -> LecturaEquivalencias:
    """Lee la plantilla llena. Los códigos se leen siempre como texto."""
    filas = leer_filas(ruta)
    indice, col_taqini, col_sayge = _buscar_encabezado(filas)
    resultado = LecturaEquivalencias()
    vistos: dict[str, int] = {}  # código Taqini -> fila donde apareció primero

    for numero, fila in enumerate(filas[indice + 1 :], start=indice + 2):
        taqini = _texto(fila, col_taqini)
        sayge = _texto(fila, col_sayge)
        if not sayge:
            if taqini:
                resultado.sin_codigo += 1  # pendiente: se ignora sin avisar
            continue
        if not taqini:
            resultado.errores.append(ErrorFila(numero, "falta el código Taqini"))
            continue
        if taqini in vistos:
            motivo = (
                f"código Taqini {taqini} repetido (ya está en la fila {vistos[taqini]})"
            )
            resultado.errores.append(ErrorFila(numero, motivo))
            continue
        vistos[taqini] = numero
        resultado.equivalencias.append(Equivalencia(numero, taqini, sayge))
    return resultado


# --- Revisar contra el catálogo y guardar ----------------------------------


def leer_codigos_actuales(conexion: psycopg.Connection) -> dict[str, str | None]:
    """{codigo_taqini: codigo_sayge actual (o None)} de todo el catálogo."""
    filas = conexion.execute("select codigo_taqini, codigo_sayge from producto")
    return dict(filas.fetchall())


def guardar_codigos(conexion: psycopg.Connection, cambios: list[Equivalencia]) -> None:
    with conexion.cursor() as cursor:
        cursor.executemany(
            """
            update producto set codigo_sayge = %s, actualizado_en = now()
            where codigo_taqini = %s
            """,
            [(e.codigo_sayge, e.codigo_taqini) for e in cambios],
        )
    conexion.commit()


def aplicar_equivalencias(
    conexion: psycopg.Connection, lectura: LecturaEquivalencias, confirmar: bool
) -> ResumenEquivalencias:
    """Revisa cada fila contra el catálogo; si confirmar, guarda las válidas."""
    actuales = leer_codigos_actuales(conexion)
    errores = list(lectura.errores)

    # 1. El código Taqini tiene que existir en el catálogo.
    existentes: list[Equivalencia] = []
    for e in lectura.equivalencias:
        if e.codigo_taqini in actuales:
            existentes.append(e)
        else:
            motivo = f"el código Taqini {e.codigo_taqini} no existe en el catálogo"
            errores.append(ErrorFila(e.numero_fila, motivo))

    # 2. Un código SAYGE no puede quedar en dos productos: si no, al buscarlo
    #    saldrían los dos. Se mira cómo quedaría todo después de cargar.
    final = {**actuales, **{e.codigo_taqini: e.codigo_sayge for e in existentes}}
    duenos: dict[str, list[str]] = {}  # código SAYGE -> códigos Taqini que lo tendrían
    for taqini, sayge in final.items():
        if sayge:
            duenos.setdefault(sayge, []).append(taqini)
    validas: list[Equivalencia] = []
    for e in existentes:
        otros = [t for t in duenos[e.codigo_sayge] if t != e.codigo_taqini]
        if otros:
            motivo = f"el código SAYGE {e.codigo_sayge} también quedaría en {otros[0]}"
            errores.append(ErrorFila(e.numero_fila, motivo))
        else:
            validas.append(e)

    # 3. Contar y guardar solo lo que cambia.
    nuevas = [e for e in validas if actuales[e.codigo_taqini] is None]
    cambian = [
        e for e in validas if actuales[e.codigo_taqini] not in (None, e.codigo_sayge)
    ]
    if confirmar and (nuevas or cambian):
        guardar_codigos(conexion, nuevas + cambian)

    return ResumenEquivalencias(
        confirmado=confirmar,
        nuevas=len(nuevas),
        cambian=len(cambian),
        sin_cambio=len(validas) - len(nuevas) - len(cambian),
        sin_codigo=lectura.sin_codigo,
        errores=sorted(errores, key=lambda error: error.numero_fila),
    )


# --- Plantilla ---------------------------------------------------------------


def generar_plantilla(conexion: psycopg.Connection) -> bytes:
    """Excel con todos los productos: código Taqini, nombre y código SAYGE.

    Las columnas de código tienen formato "Texto" (@): si el admin escribe
    00123, Excel no le borra los ceros a la izquierda.
    """
    filas = conexion.execute(
        """
        select codigo_taqini, nombre_mostrar, coalesce(codigo_sayge, '')
        from producto
        order by nombre_mostrar
        """
    ).fetchall()

    libro = Workbook()
    hoja = libro.active
    hoja.title = "Equivalencias"
    hoja.append(COLUMNAS)
    for celda in hoja[1]:
        celda.font = Font(bold=True)
    for fila in filas:
        hoja.append(list(fila))
    for letra in ("A", "C"):  # las dos columnas de código
        for celda in hoja[letra]:
            celda.number_format = "@"
    hoja.column_dimensions["A"].width = 18
    hoja.column_dimensions["B"].width = 50
    hoja.column_dimensions["C"].width = 18
    hoja.freeze_panes = "A2"  # el encabezado queda fijo al bajar

    salida = io.BytesIO()
    libro.save(salida)
    return salida.getvalue()
