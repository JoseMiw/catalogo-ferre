"""Fotos de productos: convertirlas a WebP en dos tamaños y guardarlas en
Supabase Storage.

Pillow (librería PIL) abre la foto, la gira, la achica y la guarda en WebP.
httpx hace las peticiones HTTP a la API de Storage de Supabase.
"""

import io
import os
import secrets
from dataclasses import dataclass

import httpx
import psycopg
from PIL import Image, ImageOps, UnidentifiedImageError

from app.autenticacion import url_supabase

BUCKET = "imagenes"
TAMANO_MAXIMO = 10 * 1024 * 1024  # 10 MB: una foto de celular pesa 2-6 MB
LADO_MINIATURA = 400  # px del lado más largo: tarjetas de resultados
LADO_GRANDE = 1200  # px: detalle con zoom
CALIDAD_WEBP = 80  # 0-100; 80 se ve nítido y pesa poco

# Protección de memoria: Pillow se niega a abrir imágenes de más de ~40
# megapíxeles (una foto de celular tiene 12-50). Evita que un archivo pequeño
# "explote" a gigas de memoria al abrirlo (la API solo tiene 512 MB).
Image.MAX_IMAGE_PIXELS = 50_000_000


class ImagenInvalida(ValueError):
    """El archivo no es una imagen que se pueda usar. El mensaje es para el admin."""


class ProductoNoEncontrado(LookupError):
    pass


@dataclass
class ImagenPreparada:
    miniatura: bytes
    grande: bytes


# --- Convertir (lógica pura: sin internet ni base de datos) ----------------


def _a_webp(imagen: Image.Image, lado: int) -> bytes:
    """Achica sin deformar (el lado más largo queda en `lado`) y guarda en WebP.

    thumbnail() nunca agranda: una foto chica se queda de su tamaño.
    """
    copia = imagen.copy()
    copia.thumbnail((lado, lado), Image.Resampling.LANCZOS)
    salida = io.BytesIO()  # un "archivo" en memoria
    copia.save(salida, "WEBP", quality=CALIDAD_WEBP)
    return salida.getvalue()


def preparar_imagen(datos: bytes) -> ImagenPreparada:
    """Convierte una foto (JPG, PNG, WebP...) en miniatura y grande en WebP."""
    if not datos:
        raise ImagenInvalida("El archivo está vacío.")
    if len(datos) > TAMANO_MAXIMO:
        raise ImagenInvalida("La foto pesa más de 10 MB.")
    try:
        with Image.open(io.BytesIO(datos)) as original:
            # draft(): en JPG, decodifica ya reducida (2x, 4x u 8x) si sobra
            # tamaño. Una foto de 12 MP ocupa ~4 veces menos memoria al abrirla.
            original.draft("RGB", (LADO_GRANDE, LADO_GRANDE))
            # Las fotos del celular guardan "gírame 90°" como un dato aparte
            # (EXIF). exif_transpose aplica ese giro para que no salgan echadas.
            imagen = ImageOps.exif_transpose(original)
            tiene_transparencia = (
                imagen.mode in ("RGBA", "LA") or "transparency" in imagen.info
            )
            imagen = imagen.convert("RGBA" if tiene_transparencia else "RGB")
            # Achicar ya a la versión grande: las copias que siguen son chicas
            # (una foto de 12 MP ocupa ~36 MB en memoria; una de 1200 px, ~4 MB).
            imagen.thumbnail((LADO_GRANDE, LADO_GRANDE), Image.Resampling.LANCZOS)
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError) as error:
        raise ImagenInvalida("El archivo no es una imagen válida.") from error
    return ImagenPreparada(
        miniatura=_a_webp(imagen, LADO_MINIATURA),
        grande=_a_webp(imagen, LADO_GRANDE),
    )


# --- Supabase Storage -------------------------------------------------------


def _cabeceras() -> dict[str, str]:
    """La clave secreta permite escribir en Storage. Solo vive en el servidor."""
    clave = os.environ.get("SUPABASE_SECRET_KEY", "")
    if not clave:
        raise RuntimeError("Falta SUPABASE_SECRET_KEY en el .env o en Render.")
    return {"apikey": clave, "Authorization": f"Bearer {clave}"}


def url_publica(ruta: str) -> str:
    return f"{url_supabase()}/storage/v1/object/public/{BUCKET}/{ruta}"


def ruta_desde_url(url: str | None) -> str | None:
    """De una dirección pública de nuestro bucket, saca la ruta del archivo.

    Devuelve None si la dirección no es de nuestro bucket (por ejemplo, una foto
    de prueba de otra web): esas no se tocan.
    """
    prefijo = url_publica("")
    if url and url.startswith(prefijo):
        return url.removeprefix(prefijo)
    return None


def subir_archivo(ruta: str, datos: bytes) -> None:
    """Sube un WebP. raise_for_status() lanza un error si Storage no responde 2xx."""
    respuesta = httpx.post(
        f"{url_supabase()}/storage/v1/object/{BUCKET}/{ruta}",
        content=datos,
        headers={
            **_cabeceras(),
            "Content-Type": "image/webp",
            # Cada foto tiene nombre único y nunca cambia: el navegador puede
            # guardarla en caché un año.
            "Cache-Control": "max-age=31536000",
        },
        timeout=30,
    )
    respuesta.raise_for_status()


def borrar_archivos(rutas: list[str]) -> None:
    respuesta = httpx.request(
        "DELETE",
        f"{url_supabase()}/storage/v1/object/{BUCKET}",
        json={"prefixes": rutas},
        headers=_cabeceras(),
        timeout=30,
    )
    respuesta.raise_for_status()


# --- Base de datos ----------------------------------------------------------


def leer_urls_actuales(
    conexion: psycopg.Connection, producto_id: int
) -> tuple[str | None, str | None]:
    fila = conexion.execute(
        "select imagen_url, imagen_miniatura_url from producto where id = %s",
        (producto_id,),
    ).fetchone()
    if fila is None:
        raise ProductoNoEncontrado(producto_id)
    return fila[0], fila[1]


def guardar_urls(
    conexion: psycopg.Connection, producto_id: int, grande: str, miniatura: str
) -> None:
    conexion.execute(
        """
        update producto
        set imagen_url = %s, imagen_miniatura_url = %s, actualizado_en = now()
        where id = %s
        """,
        (grande, miniatura, producto_id),
    )
    conexion.commit()  # confirmar ya, antes de borrar las fotos viejas


# --- Todo junto -------------------------------------------------------------


def guardar_imagen_producto(
    conexion: psycopg.Connection, producto_id: int, datos: bytes
) -> dict[str, str]:
    """Convierte la foto, la sube, la asigna al producto y borra la anterior."""
    anteriores = leer_urls_actuales(conexion, producto_id)  # antes: si no existe, 404
    imagen = preparar_imagen(datos)

    # Nombre único en cada subida: si se reemplaza la foto, el navegador no
    # muestra la vieja que tenía guardada en caché.
    unico = secrets.token_hex(4)  # 8 letras al azar, ej. "3f9a1c0b"
    ruta_grande = f"productos/{producto_id}/{unico}-grande.webp"
    ruta_miniatura = f"productos/{producto_id}/{unico}-miniatura.webp"
    subir_archivo(ruta_grande, imagen.grande)
    subir_archivo(ruta_miniatura, imagen.miniatura)

    urls = {
        "imagen_url": url_publica(ruta_grande),
        "imagen_miniatura_url": url_publica(ruta_miniatura),
    }
    guardar_urls(
        conexion, producto_id, urls["imagen_url"], urls["imagen_miniatura_url"]
    )

    # Borrar la foto anterior para no llenar el 1 GB gratis. Si falla no es
    # grave (el producto ya tiene la nueva): no se interrumpe la respuesta.
    viejas = [r for r in map(ruta_desde_url, anteriores) if r]
    if viejas:
        try:
            borrar_archivos(viejas)
        except httpx.HTTPError:
            pass
    return urls
