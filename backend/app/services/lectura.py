"""Lectura del export de productos (CSV o Excel).

Solo se quedan Código, Categoría y Artículo. El resto de columnas (cantidades,
importes...) se descarta aquí y nunca llega al resto del programa.
"""

import csv
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from openpyxl import load_workbook

from app.services.normalizacion import quitar_tildes

# Encabezados que nos interesan, en minúsculas y sin tildes.
COLUMNAS_PERMITIDAS = {"codigo", "categoria", "articulo"}
COLUMNAS_OBLIGATORIAS = {"codigo", "articulo"}
# El encabezado se busca en las primeras filas (en el Excel real está en la 2).
FILAS_PARA_BUSCAR_ENCABEZADO = 10


@dataclass
class FilaProducto:
    """Una fila válida del archivo, solo con los datos permitidos."""

    numero_fila: int  # como la ve el usuario en Excel (la primera es la 1)
    codigo: str
    categoria: str | None
    articulo: str


@dataclass
class ErrorFila:
    numero_fila: int
    motivo: str


@dataclass
class ResultadoLectura:
    # default_factory=list: cada resultado empieza con sus propias listas vacías.
    filas: list[FilaProducto] = field(default_factory=list)
    errores: list[ErrorFila] = field(default_factory=list)


def celda_a_texto(valor: object) -> str:
    """Convierte una celda a texto. Un número entero no lleva ".0"."""
    if valor is None:
        return ""
    # Excel puede guardar un código como número: 7750123456789.0 -> "7750123456789".
    if isinstance(valor, float) and valor.is_integer():
        valor = int(valor)
    return str(valor).strip()


def _filas_csv(ruta: Path) -> list[list[str]]:
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        return list(csv.reader(archivo))


def _filas_excel(ruta: Path) -> list[tuple[object, ...]]:
    # data_only=True: si una celda tiene fórmula, se lee su resultado.
    # read_only=True: lee fila por fila sin cargar todo el formato (menos memoria).
    libro = load_workbook(ruta, read_only=True, data_only=True)
    try:
        return list(libro.active.iter_rows(values_only=True))
    finally:
        libro.close()  # en modo read_only el archivo queda abierto hasta cerrarlo


def _buscar_encabezado(filas: Sequence[Sequence[object]]) -> tuple[int, dict[str, int]]:
    """Devuelve el índice de la fila de encabezados y la posición de cada columna."""
    for indice, fila in enumerate(filas[:FILAS_PARA_BUSCAR_ENCABEZADO]):
        posiciones: dict[str, int] = {}
        for columna, valor in enumerate(fila):
            nombre = quitar_tildes(celda_a_texto(valor).lower())
            if nombre in COLUMNAS_PERMITIDAS and nombre not in posiciones:
                posiciones[nombre] = columna
        if COLUMNAS_OBLIGATORIAS.issubset(posiciones):
            return indice, posiciones
    raise ValueError("No se encontró la fila de encabezados con Código y Artículo.")


def _valor(fila: Sequence[object], posicion: int | None) -> str:
    """El texto de una columna, o "" si no existe o la fila es más corta."""
    if posicion is None or posicion >= len(fila):
        return ""
    return celda_a_texto(fila[posicion])


def leer_filas(ruta: Path) -> Sequence[Sequence[object]]:
    """Todas las filas de un .csv o .xlsx, tal cual (sin interpretar)."""
    extension = ruta.suffix.lower()
    if extension == ".csv":
        return _filas_csv(ruta)
    if extension == ".xlsx":
        return _filas_excel(ruta)
    raise ValueError(f"Formato no soportado: {extension} (usa .csv o .xlsx).")


def leer_productos(ruta: Path) -> ResultadoLectura:
    """Lee un .csv o .xlsx y separa las filas válidas de las que tienen errores."""
    filas = leer_filas(ruta)
    indice_encabezado, posiciones = _buscar_encabezado(filas)
    resultado = ResultadoLectura()
    codigos_vistos: dict[str, int] = {}  # código -> fila donde apareció primero

    # +2: una por empezar a contar en 1 y otra por saltar el encabezado.
    primera_fila = indice_encabezado + 2
    for numero, fila in enumerate(filas[indice_encabezado + 1 :], start=primera_fila):
        codigo = _valor(fila, posiciones["codigo"])
        articulo = _valor(fila, posiciones["articulo"])
        categoria = _valor(fila, posiciones.get("categoria"))

        if not codigo and not articulo:
            continue  # fila vacía: se salta sin avisar
        if not codigo:
            resultado.errores.append(ErrorFila(numero, "falta el código"))
            continue
        if not articulo:
            resultado.errores.append(ErrorFila(numero, "falta el artículo"))
            continue
        if codigo in codigos_vistos:
            primera = codigos_vistos[codigo]
            motivo = f"código {codigo} repetido (ya está en la fila {primera})"
            resultado.errores.append(ErrorFila(numero, motivo))
            continue

        codigos_vistos[codigo] = numero
        # "categoria or None": si viene vacía ("") se guarda como None.
        resultado.filas.append(
            FilaProducto(numero, codigo, categoria or None, articulo)
        )

    return resultado
