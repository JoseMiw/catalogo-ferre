"""Importa productos desde un CSV o Excel a la base de datos.

Uso:
    py scripts/importar_productos.py ARCHIVO --grupos GRUPOS.json

Ejemplo (demo):
    py scripts/importar_productos.py scripts/demo/productos_ficticios.csv
        --grupos scripts/demo/grupos.json

Lee DATABASE_URL y PALABRAS_PROVEEDOR del archivo .env de la raíz.
"""

import argparse
import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parents[1]

# El código compartido vive en backend/app. Se agrega esa carpeta a la lista
# donde Python busca módulos, para poder escribir "from app... import ...".
sys.path.insert(0, str(RAIZ / "backend"))

from app.db import conectar  # noqa: E402 (import después de modificar sys.path)
from app.services.importacion import (  # noqa: E402
    cargar_reglas,
    guardar_productos,
    preparar_producto,
)
from app.services.lectura import leer_productos  # noqa: E402


def leer_argumentos() -> argparse.Namespace:
    """Lee lo que se escribe después del nombre del script en la terminal."""
    parser = argparse.ArgumentParser(description="Importa productos a la base.")
    parser.add_argument("archivo", type=Path, help="CSV o Excel exportado de Taqini")
    parser.add_argument(
        "--grupos", type=Path, required=True, help="JSON con las reglas de grupos"
    )
    return parser.parse_args()


def leer_palabras_proveedor() -> list[str]:
    """PALABRAS_PROVEEDOR=KTL,MXR,DSN -> ["KTL", "MXR", "DSN"]."""
    texto = os.environ.get("PALABRAS_PROVEEDOR", "")
    return [palabra.strip() for palabra in texto.split(",") if palabra.strip()]


def main() -> None:
    argumentos = leer_argumentos()
    load_dotenv(RAIZ / ".env")  # pasa las variables del .env al entorno

    palabras_proveedor = leer_palabras_proveedor()
    if not palabras_proveedor:
        print("Aviso: PALABRAS_PROVEEDOR está vacío; no se quitará ningún proveedor.")

    lectura = leer_productos(argumentos.archivo)
    total = len(lectura.filas) + len(lectura.errores)
    print(f"Leídas: {total} filas · con error: {len(lectura.errores)}")
    for error in lectura.errores:
        print(f"  Fila {error.numero_fila}: {error.motivo}")

    try:
        with conectar() as conexion:
            reglas = cargar_reglas(conexion, argumentos.grupos, palabras_proveedor)
            productos = [preparar_producto(fila, reglas) for fila in lectura.filas]
            resumen = guardar_productos(conexion, productos)
    except (RuntimeError, psycopg.OperationalError) as error:
        # sys.exit con un texto: lo muestra y termina el programa con error.
        sys.exit(f"No se pudo guardar: {error}")

    existentes = resumen.guardados - resumen.nuevos
    print(
        f"Guardadas: {resumen.guardados} "
        f"(nuevas: {resumen.nuevos}, ya existían: {existentes})"
    )


if __name__ == "__main__":
    main()
