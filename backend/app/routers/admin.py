"""Endpoints del administrador. Todos exigen haber iniciado sesión como admin."""

from typing import Annotated

import httpx
import psycopg
from fastapi import APIRouter, Depends, HTTPException, UploadFile
from pydantic import BaseModel

from app.autenticacion import admin_actual
from app.db import obtener_conexion
from app.services import imagenes

# prefix: todas las rutas de este archivo empiezan con /admin.
router = APIRouter(prefix="/admin", tags=["admin"])

# Poner "email: Admin" en un endpoint lo protege: FastAPI corre admin_actual
# antes, y si no es el admin responde 401/403 sin entrar al endpoint.
Admin = Annotated[str, Depends(admin_actual)]
Conexion = Annotated[psycopg.Connection, Depends(obtener_conexion)]


class Yo(BaseModel):
    email: str


class ImagenGuardada(BaseModel):
    imagen_url: str  # grande, para el detalle
    imagen_miniatura_url: str  # para las tarjetas


@router.get("/yo")
def yo(email: Admin) -> Yo:
    """Quién inició sesión. Sirve para comprobar que el login funciona."""
    return Yo(email=email)


@router.post("/productos/{producto_id}/imagen")
def subir_imagen(
    producto_id: int, archivo: UploadFile, email: Admin, conexion: Conexion
) -> ImagenGuardada:
    """Sube la foto de un producto: se guarda en WebP en dos tamaños.

    Es "def" (no "async def") a propósito: convertir la foto ocupa el
    procesador, y FastAPI corre las funciones "def" en un hilo aparte para no
    frenar las búsquedas de los vendedores mientras tanto.
    """
    # UploadFile: el archivo que llega del formulario. Se lee como máximo un
    # byte más del límite, para detectar si se pasa sin cargarlo entero.
    datos = archivo.file.read(imagenes.TAMANO_MAXIMO + 1)
    try:
        urls = imagenes.guardar_imagen_producto(conexion, producto_id, datos)
    except imagenes.ProductoNoEncontrado:
        raise HTTPException(status_code=404, detail="Ese producto no existe.") from None
    except imagenes.ImagenInvalida as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except httpx.HTTPError as error:
        raise HTTPException(
            status_code=502, detail="No se pudo guardar la foto en Storage."
        ) from error
    return ImagenGuardada(**urls)
