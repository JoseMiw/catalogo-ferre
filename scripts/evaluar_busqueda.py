"""Mide la calidad de la búsqueda con un set de consultas (RNF-08).

Para cada consulta revisa si alguno de los productos esperados sale en el top 5,
y muestra el porcentaje de aciertos por tipo de consulta y en total.

Uso:
    py scripts/evaluar_busqueda.py                 (set de la demo)
    py scripts/evaluar_busqueda.py --consultas data/consultas.json
"""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import psycopg
from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "backend"))

from app.db import conectar  # noqa: E402 (import después de modificar sys.path)
from app.services.busqueda import (  # noqa: E402
    buscar_hibrida,
    buscar_productos,
    buscar_semantica,
)

TOP = 5  # acierto = algún producto esperado entre los 5 primeros

# Las búsquedas que se pueden evaluar, todas con el mismo set de consultas.
MODOS = {
    "texto": buscar_productos,
    "semantica": buscar_semantica,
    "hibrida": buscar_hibrida,
}


def leer_argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evalúa la búsqueda.")
    parser.add_argument(
        "--consultas",
        type=Path,
        default=RAIZ / "scripts" / "demo" / "consultas.json",
        help="JSON con las consultas y sus códigos esperados",
    )
    parser.add_argument("--modo", choices=list(MODOS), default="texto")
    return parser.parse_args()


def ids_por_codigo(conexion: psycopg.Connection, codigos: set[str]) -> dict[str, int]:
    """{codigo_taqini: id} de los productos esperados."""
    filas = conexion.execute(
        "select codigo_taqini, id from producto where codigo_taqini = any(%s)",
        [list(codigos)],
    )
    return dict(filas.fetchall())


def main() -> None:
    argumentos = leer_argumentos()
    load_dotenv(RAIZ / ".env")
    consultas = json.loads(argumentos.consultas.read_text(encoding="utf-8"))
    buscar = MODOS[argumentos.modo]

    # defaultdict(int): un diccionario donde una clave nueva empieza en 0.
    aciertos: defaultdict[str, int] = defaultdict(int)
    totales: defaultdict[str, int] = defaultdict(int)

    try:
        with conectar() as conexion:
            codigos = {codigo for c in consultas for codigo in c["esperados"]}
            ids = ids_por_codigo(conexion, codigos)
            for faltante in sorted(codigos - ids.keys()):
                print(f"Aviso: el código esperado {faltante} no está en la base.")

            print(f"Modo: {argumentos.modo} · acierto = algún esperado en el top {TOP}")
            print()
            for c in consultas:
                esperados = {ids[codigo] for codigo in c["esperados"] if codigo in ids}
                resultado = buscar(conexion, c["consulta"], TOP)
                encontrados = [producto["id"] for producto in resultado.productos]
                # Posición (1, 2, 3...) del primer esperado que aparece, o None.
                posicion = next(
                    (i for i, ident in enumerate(encontrados, 1) if ident in esperados),
                    None,
                )

                totales[c["tipo"]] += 1
                if posicion:
                    aciertos[c["tipo"]] += 1
                estado = f"OK #{posicion}" if posicion else "FALLA"
                print(f"  {estado:6}  {c['tipo']:12} {c['consulta']}")
    except (RuntimeError, psycopg.OperationalError) as error:
        sys.exit(f"No se pudo evaluar: {error}")

    print()
    for tipo, total in totales.items():
        print(
            f"  {tipo:12} {aciertos[tipo]:>2}/{total:<2} {aciertos[tipo] / total:>5.0%}"
        )
    suma_aciertos, suma_total = sum(aciertos.values()), sum(totales.values())
    porcentaje = suma_aciertos / suma_total
    print(f"  {'TOTAL':12} {suma_aciertos:>2}/{suma_total:<2} {porcentaje:>5.0%}")


if __name__ == "__main__":
    main()
