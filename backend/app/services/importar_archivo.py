"""Importar productos desde un archivo subido en /admin.

Reutiliza las mismas piezas que scripts/importar_productos.py (leer, preparar y
guardar), así la página y el script importan exactamente igual.

"Revisar" e "Importar" corren el MISMO código: revisar hace todo dentro de una
transacción y al final la deshace (rollback), como si nunca hubiera pasado.
"""

import os
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import psycopg

from app.services.importacion import cargar_reglas, guardar_productos, preparar_producto
from app.services.lectura import ErrorFila, leer_productos

RAIZ = Path(__file__).resolve().parents[3]
GRUPOS_DEMO = RAIZ / "scripts" / "demo" / "grupos.json"
TAMANO_MAXIMO = 5 * 1024 * 1024  # 5 MB: el export real de ~5,000 filas pesa ~1 MB
EXTENSIONES = {".csv", ".xlsx"}


class ArchivoInvalido(ValueError):
    """El archivo no se puede importar. El mensaje es para el admin."""


@dataclass
class ResumenImportacion:
    confirmado: bool  # False = solo se revisó, no se guardó nada
    leidas: int
    nuevas: int
    actualizadas: int
    sin_embedding: int  # productos que quedan (o quedarían) sin embedding
    errores: list[ErrorFila] = field(default_factory=list)


def leer_palabras_proveedor() -> list[str]:
    """PALABRAS_PROVEEDOR=KTL,MXR,DSN -> ["KTL", "MXR", "DSN"]."""
    texto = os.environ.get("PALABRAS_PROVEEDOR", "")
    return [palabra.strip() for palabra in texto.split(",") if palabra.strip()]


def ruta_reglas_grupos() -> Path:
    """GRUPOS_JSON en el entorno, o el de la demo si no está.

    El grupos.json del negocio real no va en el repo: en Render se sube como
    "Secret File" y GRUPOS_JSON apunta a él (ej. /etc/secrets/grupos.json).
    """
    return Path(os.environ.get("GRUPOS_JSON") or GRUPOS_DEMO)


# [T]: "cualquier tipo". Así la función devuelve lo mismo que devuelva el
# lector que se le pase (productos, equivalencias...).
def leer_archivo_subido[T](nombre: str, datos: bytes, leer: Callable[[Path], T]) -> T:
    """Valida un archivo subido y lo lee con `leer`, que recibe una ruta.

    Los lectores trabajan con rutas: el archivo se guarda un momento en una
    carpeta temporal, que se borra sola (con todo adentro) al salir del "with".
    """
    extension = Path(nombre).suffix.lower()
    if extension not in EXTENSIONES:
        raise ArchivoInvalido("Sube el archivo en .xlsx o .csv.")
    if len(datos) > TAMANO_MAXIMO:
        raise ArchivoInvalido("El archivo pesa más de 5 MB.")
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = Path(carpeta) / f"subido{extension}"
        ruta.write_bytes(datos)
        try:
            return leer(ruta)
        except ValueError as error:  # ej. no encontró los encabezados
            raise ArchivoInvalido(str(error)) from error
        except Exception as error:  # Excel dañado, CSV con otra codificación...
            raise ArchivoInvalido("No se pudo leer el archivo.") from error


def contar_sin_embedding(conexion: psycopg.Connection) -> int:
    fila = conexion.execute(
        "select count(*) from producto where embedding is null"
    ).fetchone()
    return fila[0] if fila else 0


def importar_archivo(
    conexion: psycopg.Connection, nombre: str, datos: bytes, confirmar: bool
) -> ResumenImportacion:
    """Lee el archivo, prepara los productos y los guarda (o solo revisa)."""
    lectura = leer_archivo_subido(nombre, datos, leer_productos)

    reglas = cargar_reglas(conexion, ruta_reglas_grupos(), leer_palabras_proveedor())
    productos = [preparar_producto(fila, reglas) for fila in lectura.filas]
    guardado = guardar_productos(conexion, productos)
    sin_embedding = contar_sin_embedding(conexion)

    if confirmar:
        conexion.commit()
    else:
        conexion.rollback()  # deshacer todo: revisar no cambia la base

    return ResumenImportacion(
        confirmado=confirmar,
        leidas=len(lectura.filas) + len(lectura.errores),
        nuevas=guardado.nuevos,
        actualizadas=guardado.guardados - guardado.nuevos,
        sin_embedding=sin_embedding,
        errores=lectura.errores,
    )
