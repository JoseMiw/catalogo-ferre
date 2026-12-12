"""Importar desde /admin, sin base de datos: la conexión es falsa y anota si se
confirmó (commit) o se deshizo (rollback). Lo de guardar en la base ya lo
prueban los tests del importador; aquí se prueba el flujo revisar/importar."""

from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook

from app.db import obtener_conexion
from app.main import app
from app.services import importar_archivo
from app.services.clasificacion import cargar_reglas_grupos
from app.services.importacion import (
    ProductoPreparado,
    ReglasImportacion,
    ResumenGuardado,
)

DEMO = Path(__file__).resolve().parents[2] / "scripts" / "demo"
CSV = (
    "#,Código,Tipo Art.,Categoría,Artículo,Cantidad,Importe\n"
    "1,T3010,PRODUCTO,PEGAMENTOS,PEGAM PARA PVC 1/16 GL OATEY,23,622.71\n"
    "2,,PRODUCTO,CINTAS,CINTA AISLANTE,5,10.00\n"  # sin código: error
    "3,M6836,PRODUCTO,GASFITERIA,LLAVE DE PASO 1,24,1252.96\n"
).encode()

cliente = TestClient(app)


@dataclass
class ConexionFalsa:
    commits: int = 0
    rollbacks: int = 0
    guardados: list[ProductoPreparado] = field(default_factory=list)

    def commit(self) -> None:
        self.commits += 1

    def rollback(self) -> None:
        self.rollbacks += 1


@pytest.fixture
def conexion(monkeypatch: pytest.MonkeyPatch) -> Iterator[ConexionFalsa]:
    """Reemplaza la base: reglas vacías, y guardar solo anota los productos."""
    falsa = ConexionFalsa()

    def guardar(conexion: Any, productos: list[ProductoPreparado]) -> ResumenGuardado:
        falsa.guardados.extend(productos)
        return ResumenGuardado(guardados=len(productos), nuevos=1)

    # Las reglas de grupos salen del grupos.json de la demo, sin marcas ni sinónimos.
    monkeypatch.setattr(
        importar_archivo,
        "cargar_reglas",
        lambda conexion, ruta, palabras: ReglasImportacion(
            grupos=cargar_reglas_grupos(ruta)
        ),
    )
    monkeypatch.setattr(importar_archivo, "guardar_productos", guardar)
    monkeypatch.setattr(importar_archivo, "contar_sin_embedding", lambda conexion: 2)
    app.dependency_overrides[obtener_conexion] = lambda: falsa
    yield falsa
    app.dependency_overrides.clear()


def importar(
    datos: bytes, cabeceras: dict[str, str], nombre: str = "export.csv", **params: Any
) -> Any:
    return cliente.post(
        "/admin/importar",
        params=params,
        files={"archivo": (nombre, datos, "application/octet-stream")},
        headers=cabeceras,
    )


def test_sin_login_responde_401() -> None:
    assert importar(CSV, cabeceras={}).status_code == 401


def test_revisar_no_guarda_nada(
    conexion: ConexionFalsa, cabeceras_admin: dict[str, str]
) -> None:
    respuesta = importar(CSV, cabeceras_admin)

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "confirmado": False,
        "leidas": 3,
        "nuevas": 1,
        "actualizadas": 1,
        "sin_embedding": 2,
        "errores": [{"fila": 3, "motivo": "falta el código"}],
    }
    assert conexion.rollbacks == 1
    assert conexion.commits == 0


def test_importar_confirmado_guarda(
    conexion: ConexionFalsa, cabeceras_admin: dict[str, str]
) -> None:
    respuesta = importar(CSV, cabeceras_admin, confirmar="true")

    assert respuesta.json()["confirmado"] is True
    assert conexion.commits == 1
    assert conexion.rollbacks == 0


def test_precio_y_cantidad_nunca_llegan_a_guardarse(
    conexion: ConexionFalsa, cabeceras_admin: dict[str, str]
) -> None:
    importar(CSV, cabeceras_admin, confirmar="true")

    codigos = [p.codigo_taqini for p in conexion.guardados]
    assert codigos == ["T3010", "M6836"]
    for producto in conexion.guardados:
        texto = repr(producto)
        assert "622.71" not in texto and "1252.96" not in texto


def test_excel_tambien_se_importa(
    conexion: ConexionFalsa, cabeceras_admin: dict[str, str], tmp_path: Path
) -> None:
    libro = Workbook()
    hoja = libro.active
    hoja.append(["Reporte de ventas"])  # título arriba, como el export real
    hoja.append(["#", "Código", "Categoría", "Artículo", "Importe"])
    hoja.append([1, "011038", "TUBERIAS", "TUBO PVC 3/4", 99.5])
    ruta = tmp_path / "export.xlsx"
    libro.save(ruta)

    respuesta = importar(ruta.read_bytes(), cabeceras_admin, nombre="export.xlsx")

    assert respuesta.status_code == 200
    assert [p.codigo_taqini for p in conexion.guardados] == ["011038"]


@pytest.mark.parametrize(
    ("nombre", "datos", "mensaje"),
    [
        ("foto.jpg", b"...", "Sube el archivo de productos en .xlsx o .csv."),
        ("export.csv", b"a,b,c\n1,2,3\n", "No se encontró la fila de encabezados"),
        ("export.xlsx", b"esto no es un Excel", "No se pudo leer el archivo."),
    ],
)
def test_archivos_invalidos_responden_400(
    conexion: ConexionFalsa,
    cabeceras_admin: dict[str, str],
    nombre: str,
    datos: bytes,
    mensaje: str,
) -> None:
    respuesta = importar(datos, cabeceras_admin, nombre=nombre)

    assert respuesta.status_code == 400
    assert respuesta.json()["detail"].startswith(mensaje)
    assert conexion.guardados == []


def test_archivo_de_mas_de_5_mb_responde_400(
    conexion: ConexionFalsa, cabeceras_admin: dict[str, str]
) -> None:
    grande = b"x" * (importar_archivo.TAMANO_MAXIMO + 1)

    respuesta = importar(grande, cabeceras_admin)

    assert respuesta.status_code == 400
    assert "5 MB" in respuesta.json()["detail"]


def test_grupos_json_por_defecto_es_el_de_la_demo(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GRUPOS_JSON", raising=False)
    assert importar_archivo.ruta_reglas_grupos() == DEMO / "grupos.json"

    monkeypatch.setenv("GRUPOS_JSON", "/etc/secrets/grupos.json")
    assert importar_archivo.ruta_reglas_grupos() == Path("/etc/secrets/grupos.json")
