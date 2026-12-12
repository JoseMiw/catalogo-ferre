"""Endpoints del administrador. Todos exigen haber iniciado sesión como admin."""

from typing import Annotated

import httpx
import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query, Response, UploadFile
from pydantic import BaseModel

from app.autenticacion import admin_actual
from app.db import obtener_conexion
from app.services import equivalencias, imagenes, importar_archivo, vitrina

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


class FilaConError(BaseModel):
    fila: int  # número de fila como se ve en Excel
    motivo: str


class ResumenImportacion(BaseModel):
    confirmado: bool  # False = solo se revisó; no se guardó nada
    leidas: int
    nuevas: int
    actualizadas: int
    sin_embedding: int
    errores: list[FilaConError]


class ResumenEquivalencias(BaseModel):
    confirmado: bool
    nuevas: int  # productos que no tenían código SAYGE
    cambian: int  # tenían otro código SAYGE
    sin_cambio: int
    sin_codigo: int  # filas con codigo_sayge vacío: se ignoran
    errores: list[FilaConError]


class SeleccionVitrina(BaseModel):
    ids: list[int]  # productos de la vitrina, en el orden en que pasan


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


@router.post("/importar")
def importar(
    archivo: UploadFile,
    email: Admin,
    conexion: Conexion,
    confirmar: Annotated[bool, Query()] = False,
) -> ResumenImportacion:
    """Importa el archivo de productos (.xlsx o .csv).

    Con confirmar=false (por defecto) solo REVISA: hace todo y lo deshace, para
    mostrar cuántas filas serían nuevas, cuántas se actualizarían y cuáles tienen
    error. Con confirmar=true guarda de verdad.
    """
    datos = archivo.file.read(importar_archivo.TAMANO_MAXIMO + 1)
    try:
        resumen = importar_archivo.importar_archivo(
            conexion, archivo.filename or "", datos, confirmar
        )
    except importar_archivo.ArchivoInvalido as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    return ResumenImportacion(
        confirmado=resumen.confirmado,
        leidas=resumen.leidas,
        nuevas=resumen.nuevas,
        actualizadas=resumen.actualizadas,
        sin_embedding=resumen.sin_embedding,
        errores=[
            FilaConError(fila=e.numero_fila, motivo=e.motivo) for e in resumen.errores
        ],
    )


@router.get("/equivalencias/plantilla")
def plantilla_equivalencias(email: Admin, conexion: Conexion) -> Response:
    """Excel con todos los productos para ir llenando su código SAYGE."""
    return Response(
        content=equivalencias.generar_plantilla(conexion),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        # attachment: el navegador lo descarga en vez de intentar abrirlo.
        headers={"Content-Disposition": 'attachment; filename="plantilla_sayge.xlsx"'},
    )


@router.post("/equivalencias")
def cargar_equivalencias(
    archivo: UploadFile,
    email: Admin,
    conexion: Conexion,
    confirmar: Annotated[bool, Query()] = False,
) -> ResumenEquivalencias:
    """Carga códigos SAYGE (columnas codigo_taqini y codigo_sayge).

    Con confirmar=false solo revisa. Las filas sin código SAYGE se ignoran.
    """
    datos = archivo.file.read(importar_archivo.TAMANO_MAXIMO + 1)
    try:
        lectura = importar_archivo.leer_archivo_subido(
            archivo.filename or "", datos, equivalencias.leer_equivalencias
        )
    except importar_archivo.ArchivoInvalido as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    resumen = equivalencias.aplicar_equivalencias(conexion, lectura, confirmar)
    return ResumenEquivalencias(
        confirmado=resumen.confirmado,
        nuevas=resumen.nuevas,
        cambian=resumen.cambian,
        sin_cambio=resumen.sin_cambio,
        sin_codigo=resumen.sin_codigo,
        errores=[
            FilaConError(fila=e.numero_fila, motivo=e.motivo) for e in resumen.errores
        ],
    )


# PUT (y no POST): "reemplaza esto entero por lo que te mando". Mandar dos veces
# la misma lista deja todo igual; POST suele usarse para crear algo nuevo.
@router.put("/vitrina", status_code=204)
def guardar_vitrina(
    seleccion: SeleccionVitrina, email: Admin, conexion: Conexion
) -> None:
    """Reemplaza la vitrina por estos productos, en este orden (máx. 50)."""
    try:
        vitrina.guardar_vitrina(conexion, seleccion.ids)
    except vitrina.VitrinaInvalida as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
