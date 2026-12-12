"""Subida de fotos, sin internet ni Supabase: las fotos se crean en memoria
con Pillow, y Storage y la base de datos se reemplazan por versiones falsas."""

import io
from collections.abc import Iterator
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from app.services import imagenes

# La misma dirección que usa el fixture cabeceras_admin de conftest.py.
URL = "https://proyecto-prueba.supabase.co"
PREFIJO = f"{URL}/storage/v1/object/public/imagenes/"

cliente = TestClient(app)


def foto(ancho: int, alto: int, formato: str = "JPEG", **extra: Any) -> bytes:
    """Una foto de un solo color, guardada en memoria como lo haría un celular."""
    salida = io.BytesIO()
    modo = "RGBA" if formato == "PNG" else "RGB"
    Image.new(modo, (ancho, alto), "steelblue").save(salida, formato, **extra)
    return salida.getvalue()


def medidas(webp: bytes) -> tuple[int, int]:
    with Image.open(io.BytesIO(webp)) as imagen:
        assert imagen.format == "WEBP"
        return imagen.size


# --- preparar_imagen: convertir -------------------------------------------


def test_foto_grande_genera_dos_tamanos_sin_deformar() -> None:
    preparada = imagenes.preparar_imagen(foto(4000, 3000))

    assert medidas(preparada.grande) == (1200, 900)
    assert medidas(preparada.miniatura) == (400, 300)


def test_foto_chica_no_se_agranda() -> None:
    preparada = imagenes.preparar_imagen(foto(300, 200))

    assert medidas(preparada.grande) == (300, 200)
    assert medidas(preparada.miniatura) == (300, 200)


def test_foto_vertical_del_celular_queda_derecha() -> None:
    # El celular guarda la foto "echada" (4000x3000) con el dato EXIF
    # "girar 90°" (Orientation = 6). Al convertirla debe quedar vertical.
    exif = Image.Exif()
    exif[0x0112] = 6  # 0x0112 = etiqueta Orientation
    preparada = imagenes.preparar_imagen(foto(4000, 3000, exif=exif))

    assert medidas(preparada.grande) == (900, 1200)


def test_png_con_transparencia_se_acepta() -> None:
    preparada = imagenes.preparar_imagen(foto(800, 800, "PNG"))

    assert medidas(preparada.miniatura) == (400, 400)


def test_rechaza_lo_que_no_es_imagen() -> None:
    with pytest.raises(imagenes.ImagenInvalida):
        imagenes.preparar_imagen(b"esto es un PDF o un texto, no una foto")


def test_rechaza_archivo_vacio() -> None:
    with pytest.raises(imagenes.ImagenInvalida):
        imagenes.preparar_imagen(b"")


def test_rechaza_foto_de_mas_de_10_mb() -> None:
    with pytest.raises(imagenes.ImagenInvalida, match="10 MB"):
        imagenes.preparar_imagen(b"x" * (imagenes.TAMANO_MAXIMO + 1))


# --- guardar_imagen_producto: Storage y base de datos falsos ---------------


@pytest.fixture
def almacen(monkeypatch: pytest.MonkeyPatch) -> Iterator[dict[str, Any]]:
    """Reemplaza Storage y la base de datos por un diccionario en memoria."""
    monkeypatch.setenv("SUPABASE_URL", URL)
    estado: dict[str, Any] = {
        "archivos": {},  # ruta -> bytes
        "borrados": [],
        # producto 7 ya tenía una foto propia; el 8 tenía una de otra web.
        "productos": {
            7: (
                PREFIJO + "productos/7/viejo-grande.webp",
                PREFIJO + "productos/7/viejo-miniatura.webp",
            ),
            8: ("https://otra-web.com/martillo.jpg", None),
        },
    }

    def leer(conexion: Any, producto_id: int) -> tuple[str | None, str | None]:
        if producto_id not in estado["productos"]:
            raise imagenes.ProductoNoEncontrado(producto_id)
        return estado["productos"][producto_id]

    def guardar(conexion: Any, producto_id: int, grande: str, mini: str) -> None:
        estado["productos"][producto_id] = (grande, mini)

    monkeypatch.setattr(imagenes, "leer_urls_actuales", leer)
    monkeypatch.setattr(imagenes, "guardar_urls", guardar)
    monkeypatch.setattr(
        imagenes,
        "subir_archivo",
        lambda ruta, datos: estado["archivos"].update({ruta: datos}),
    )
    monkeypatch.setattr(imagenes, "borrar_archivos", estado["borrados"].extend)
    yield estado


def test_guarda_y_borra_la_foto_anterior(almacen: dict[str, Any]) -> None:
    urls = imagenes.guardar_imagen_producto(None, 7, foto(2000, 2000))

    assert urls["imagen_url"].startswith(PREFIJO + "productos/7/")
    assert urls["imagen_url"].endswith("-grande.webp")
    assert urls["imagen_miniatura_url"].endswith("-miniatura.webp")
    assert len(almacen["archivos"]) == 2
    assert almacen["productos"][7] == (urls["imagen_url"], urls["imagen_miniatura_url"])
    assert sorted(almacen["borrados"]) == [
        "productos/7/viejo-grande.webp",
        "productos/7/viejo-miniatura.webp",
    ]


def test_no_borra_fotos_que_no_son_del_bucket(almacen: dict[str, Any]) -> None:
    imagenes.guardar_imagen_producto(None, 8, foto(500, 500))

    assert almacen["borrados"] == []


def test_cada_subida_usa_un_nombre_nuevo(almacen: dict[str, Any]) -> None:
    primera = imagenes.guardar_imagen_producto(None, 7, foto(500, 500))
    segunda = imagenes.guardar_imagen_producto(None, 7, foto(500, 500))

    assert primera["imagen_url"] != segunda["imagen_url"]


def test_producto_inexistente_no_sube_nada(almacen: dict[str, Any]) -> None:
    with pytest.raises(imagenes.ProductoNoEncontrado):
        imagenes.guardar_imagen_producto(None, 999, foto(500, 500))

    assert almacen["archivos"] == {}


def test_si_falla_el_borrado_igual_responde(
    almacen: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    def fallar(rutas: list[str]) -> None:
        raise httpx.ConnectError("Storage no responde")

    monkeypatch.setattr(imagenes, "borrar_archivos", fallar)

    urls = imagenes.guardar_imagen_producto(None, 7, foto(500, 500))
    assert urls["imagen_url"].startswith(PREFIJO)


# --- El endpoint ------------------------------------------------------------


def subir(producto_id: int, datos: bytes, cabeceras: dict[str, str]) -> Any:
    return cliente.post(
        f"/admin/productos/{producto_id}/imagen",
        files={"archivo": ("foto.jpg", datos, "image/jpeg")},
        headers=cabeceras,
    )


def test_endpoint_sin_login_responde_401() -> None:
    assert subir(7, foto(500, 500), cabeceras={}).status_code == 401


def test_endpoint_sube_la_foto(
    sin_base_de_datos: None, almacen: dict[str, Any], cabeceras_admin: dict[str, str]
) -> None:
    respuesta = subir(7, foto(500, 500), cabeceras_admin)

    assert respuesta.status_code == 200
    assert respuesta.json()["imagen_miniatura_url"].endswith("-miniatura.webp")


def test_endpoint_producto_inexistente_responde_404(
    sin_base_de_datos: None, almacen: dict[str, Any], cabeceras_admin: dict[str, str]
) -> None:
    assert subir(999, foto(500, 500), cabeceras_admin).status_code == 404


def test_endpoint_archivo_invalido_responde_400(
    sin_base_de_datos: None, almacen: dict[str, Any], cabeceras_admin: dict[str, str]
) -> None:
    respuesta = subir(7, b"no soy una foto", cabeceras_admin)

    assert respuesta.status_code == 400
    assert respuesta.json()["detail"] == "El archivo no es una imagen válida."
