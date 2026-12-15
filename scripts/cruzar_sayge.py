"""Busca el código SAYGE de cada producto de Taqini comparando los nombres.

Uso:
    py scripts/cruzar_sayge.py TAQINI.xlsx SAYGE.xlsx

TAQINI.xlsx es el export de siempre. SAYGE.xlsx no lleva encabezados: columna A
el código y columna B el nombre. Crea "resultado_sayge.xlsx" junto al de SAYGE,
con las hojas Seguros, Dudosos y Sin pareja. No modifica los dos archivos
originales ni toca la base de datos.
"""

import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv
from openpyxl import Workbook
from openpyxl.styles import Font

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "backend"))

from app.services.cruce import Cruce, Estado, cruzar, leer_sayge  # noqa: E402
from app.services.importar_archivo import leer_palabras_proveedor  # noqa: E402
from app.services.lectura import leer_filas, leer_productos  # noqa: E402
from app.services.nombres import quitar_proveedor  # noqa: E402

# Las cuatro primeras son iguales en Seguros y Dudosos, para poder copiar filas
# de una hoja a la otra. /admin solo lee codigo_taqini y codigo_sayge.
COLUMNAS = ["codigo_taqini", "codigo_sayge", "nombre_taqini", "nombre_sayge"]
ANCHOS = {"A": 18, "B": 14, "C": 55, "D": 55, "E": 10, "F": 45}


def leer_argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Cruza Taqini con SAYGE por nombre.")
    parser.add_argument("taqini", type=Path, help="Excel exportado de Taqini")
    parser.add_argument("sayge", type=Path, help="Excel de SAYGE (A código, B nombre)")
    return parser.parse_args()


def agregar_hoja(
    libro: Workbook, titulo: str, columnas: list[str], filas: list[list[str | int]]
) -> None:
    hoja = libro.create_sheet(titulo)
    hoja.append(columnas)
    for celda in hoja[1]:
        celda.font = Font(bold=True)
    for fila in filas:
        hoja.append(fila)
    for letra in ("A", "B"):  # códigos como Texto: Excel no les borra los ceros
        for celda in hoja[letra]:
            celda.number_format = "@"
    for letra, ancho in ANCHOS.items():
        hoja.column_dimensions[letra].width = ancho
    hoja.freeze_panes = "A2"  # los títulos quedan fijos al bajar
    hoja.auto_filter.ref = hoja.dimensions


def crear_resultado(cruces: list[Cruce], siglas: list[str]) -> Workbook:
    filas: dict[Estado, list[list[str | int]]] = {estado: [] for estado in Estado}
    for cruce in cruces:
        nombre = quitar_proveedor(cruce.nombre, siglas)
        if cruce.estado is Estado.SIN_PAREJA:
            filas[cruce.estado].append([cruce.codigo_taqini, "", nombre])
        for c in cruce.candidatos:
            nombre_sayge = quitar_proveedor(c.sayge.nombre, siglas)
            fila = [cruce.codigo_taqini, c.sayge.codigo, nombre, nombre_sayge]
            filas[cruce.estado].append([*fila, c.parecido, c.motivo or ""])

    libro = Workbook()
    libro.remove(libro.active)  # la hoja vacía que trae por defecto
    # "Seguros" va primero: es la hoja que leerá /admin.
    agregar_hoja(libro, "Seguros", [*COLUMNAS, "parecido"], filas[Estado.SEGURO])
    agregar_hoja(
        libro, "Dudosos", [*COLUMNAS, "parecido", "motivo"], filas[Estado.DUDOSO]
    )
    agregar_hoja(libro, "Sin pareja", COLUMNAS[:3], filas[Estado.SIN_PAREJA])
    libro.active = 0
    return libro


def main() -> None:
    argumentos = leer_argumentos()
    load_dotenv(RAIZ / ".env")
    siglas = leer_palabras_proveedor()

    salida = argumentos.sayge.with_name("resultado_sayge.xlsx")
    if salida.exists():  # podría tener revisiones hechas a mano
        sys.exit(f"Ya existe {salida}. Muévelo o bórralo y vuelve a correr.")

    try:
        taqini = leer_productos(argumentos.taqini).filas
        sayge, errores = leer_sayge(leer_filas(argumentos.sayge))
    except (OSError, ValueError) as error:
        sys.exit(f"No se pudo leer: {error}")

    print(f"Taqini: {len(taqini)} productos · SAYGE: {len(sayge)} sin repetidos")
    if errores:
        numeros = ", ".join(str(error.numero_fila) for error in errores[:20])
        print(f"Filas de SAYGE incompletas: {len(errores)} (filas {numeros})")

    cruces = cruzar([(p.codigo, p.articulo) for p in taqini], sayge, siglas)
    crear_resultado(cruces, siglas).save(salida)

    for estado in Estado:
        print(f"  {estado}: {sum(c.estado is estado for c in cruces)}")
    print(f"Resultado: {salida}")


if __name__ == "__main__":
    main()
