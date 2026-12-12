"""Equivalencias SAYGE, sin base de datos: el catálogo es un diccionario falso
{codigo_taqini: codigo_sayge actual} y guardar solo anota lo que se guardaría."""

import io
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook, load_workbook

from app.main import app
from app.services import equivalencias
from app.services.equivalencias import Equivalencia, LecturaEquivalencias

cliente = TestClient(app)

# Catálogo falso: dos productos sin código SAYGE y uno que ya tiene S-1.
CATALOGO = {"011038": None, "M6836": None, "T1139": "S-1"}


def csv(texto: str, tmp_path: Path) -> Path:
    ruta = tmp_path / "equivalencias.csv"
    ruta.write_text(texto, encoding="utf-8")
    return ruta


# --- Leer el archivo ---------------------------------------------------------


def test_lee_solo_las_filas_con_codigo_sayge(tmp_path: Path) -> None:
    ruta = csv(
        "codigo_taqini,nombre,codigo_sayge\n"
        "011038,Tubo PVC 3/4,S-10\n"
        "M6836,Llave de paso 1,\n"  # vacío: todavía no lo buscó
        "T1139,Martillo 20 oz,S-11\n",
        tmp_path,
    )

    lectura = equivalencias.leer_equivalencias(ruta)

    assert [(e.codigo_taqini, e.codigo_sayge) for e in lectura.equivalencias] == [
        ("011038", "S-10"),
        ("T1139", "S-11"),
    ]
    assert lectura.sin_codigo == 1
    assert lectura.errores == []


def test_encabezados_escritos_a_mano_con_tildes_y_espacios(tmp_path: Path) -> None:
    ruta = csv("Código Taqini,Código SAYGE\n011038,S-10\n", tmp_path)

    assert len(equivalencias.leer_equivalencias(ruta).equivalencias) == 1


def test_excel_conserva_ceros_a_la_izquierda(tmp_path: Path) -> None:
    libro = Workbook()
    libro.active.append(["codigo_taqini", "codigo_sayge"])
    libro.active.append(["011038", "00123"])  # guardados como texto
    ruta = tmp_path / "equivalencias.xlsx"
    libro.save(ruta)

    lectura = equivalencias.leer_equivalencias(ruta)

    assert lectura.equivalencias[0].codigo_sayge == "00123"


def test_errores_de_lectura(tmp_path: Path) -> None:
    ruta = csv(
        "codigo_taqini,codigo_sayge\n"
        ",S-10\n"  # fila 2: falta el código Taqini
        "011038,S-11\n"
        "011038,S-12\n",  # fila 4: repetido
        tmp_path,
    )

    errores = equivalencias.leer_equivalencias(ruta).errores

    assert [(e.numero_fila, e.motivo) for e in errores] == [
        (2, "falta el código Taqini"),
        (4, "código Taqini 011038 repetido (ya está en la fila 3)"),
    ]


def test_sin_encabezados_avisa(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="codigo_taqini y codigo_sayge"):
        equivalencias.leer_equivalencias(csv("a,b\n1,2\n", tmp_path))


# --- Revisar contra el catálogo y guardar ----------------------------------


@pytest.fixture
def catalogo(monkeypatch: pytest.MonkeyPatch) -> Iterator[list[Equivalencia]]:
    """Catálogo falso; la lista que se devuelve anota lo que se guardó."""
    guardadas: list[Equivalencia] = []
    monkeypatch.setattr(
        equivalencias, "leer_codigos_actuales", lambda conexion: dict(CATALOGO)
    )
    monkeypatch.setattr(
        equivalencias,
        "guardar_codigos",
        lambda conexion, cambios: guardadas.extend(cambios),
    )
    yield guardadas


def lectura(*filas: tuple[str, str]) -> LecturaEquivalencias:
    return LecturaEquivalencias(
        equivalencias=[
            Equivalencia(numero, taqini, sayge)
            for numero, (taqini, sayge) in enumerate(filas, start=2)
        ]
    )


def test_cuenta_nuevas_cambios_y_sin_cambio(catalogo: list[Equivalencia]) -> None:
    resumen = equivalencias.aplicar_equivalencias(
        None,
        lectura(("011038", "S-10"), ("T1139", "S-1"), ("M6836", "S-20")),
        confirmar=False,
    )

    assert (resumen.nuevas, resumen.cambian, resumen.sin_cambio) == (2, 0, 1)
    assert catalogo == []  # revisar no guarda nada


def test_confirmar_guarda_nuevas_y_cambios(catalogo: list[Equivalencia]) -> None:
    equivalencias.aplicar_equivalencias(
        None, lectura(("011038", "S-10"), ("T1139", "S-99")), confirmar=True
    )

    assert [(e.codigo_taqini, e.codigo_sayge) for e in catalogo] == [
        ("011038", "S-10"),  # nueva
        ("T1139", "S-99"),  # cambia: antes era S-1
    ]


def test_confirmar_no_vuelve_a_guardar_lo_que_no_cambia(
    catalogo: list[Equivalencia],
) -> None:
    equivalencias.aplicar_equivalencias(None, lectura(("T1139", "S-1")), confirmar=True)

    assert catalogo == []  # T1139 ya tenía S-1


def test_codigo_taqini_que_no_existe(catalogo: list[Equivalencia]) -> None:
    resumen = equivalencias.aplicar_equivalencias(
        None, lectura(("999999", "S-10")), confirmar=True
    )

    assert (
        resumen.errores[0].motivo == "el código Taqini 999999 no existe en el catálogo"
    )
    assert catalogo == []


def test_codigo_sayge_que_ya_tiene_otro_producto(catalogo: list[Equivalencia]) -> None:
    # S-1 ya es de T1139 en la base.
    resumen = equivalencias.aplicar_equivalencias(
        None, lectura(("011038", "S-1")), confirmar=True
    )

    assert resumen.errores[0].motivo == "el código SAYGE S-1 también quedaría en T1139"
    assert catalogo == []


def test_mismo_codigo_sayge_para_dos_productos_del_archivo(
    catalogo: list[Equivalencia],
) -> None:
    resumen = equivalencias.aplicar_equivalencias(
        None, lectura(("011038", "S-50"), ("M6836", "S-50")), confirmar=True
    )

    assert [e.numero_fila for e in resumen.errores] == [2, 3]
    assert catalogo == []


def test_intercambiar_codigos_entre_dos_productos_es_valido(
    catalogo: list[Equivalencia],
) -> None:
    # T1139 deja S-1 y se lo pasa a 011038 en el mismo archivo.
    resumen = equivalencias.aplicar_equivalencias(
        None, lectura(("011038", "S-1"), ("T1139", "S-2")), confirmar=True
    )

    assert resumen.errores == []
    assert len(catalogo) == 2


# --- Plantilla ---------------------------------------------------------------


class ConexionPlantilla:
    def execute(self, sql: str) -> Any:
        class Resultado:
            def fetchall(self) -> list[tuple[str, str, str]]:
                return [
                    ("011038", "Tubo PVC 3/4 Pavco", ""),
                    ("T1139", "Martillo 20 oz Pretul", "S-1"),
                ]

        return Resultado()


def test_plantilla_tiene_todos_los_productos_y_codigos_como_texto() -> None:
    datos = equivalencias.generar_plantilla(ConexionPlantilla())  # type: ignore[arg-type]

    hoja = load_workbook(io.BytesIO(datos)).active
    filas = list(hoja.iter_rows(values_only=True))
    assert filas[0] == ("codigo_taqini", "nombre", "codigo_sayge")
    assert filas[1][:2] == ("011038", "Tubo PVC 3/4 Pavco")
    assert filas[2] == ("T1139", "Martillo 20 oz Pretul", "S-1")
    assert hoja["C2"].number_format == "@"  # escribir 00123 no pierde los ceros


# --- Endpoints ---------------------------------------------------------------


def test_endpoints_sin_login_responden_401() -> None:
    assert cliente.get("/admin/equivalencias/plantilla").status_code == 401
    respuesta = cliente.post(
        "/admin/equivalencias", files={"archivo": ("e.csv", b"x", "text/csv")}
    )
    assert respuesta.status_code == 401


def test_endpoint_revisa_el_archivo(
    sin_base_de_datos: None,
    catalogo: list[Equivalencia],
    cabeceras_admin: dict[str, str],
) -> None:
    contenido = b"codigo_taqini,nombre,codigo_sayge\n011038,Tubo,S-10\nM6836,Llave,\n"

    respuesta = cliente.post(
        "/admin/equivalencias",
        files={"archivo": ("plantilla.csv", contenido, "text/csv")},
        headers=cabeceras_admin,
    )

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "confirmado": False,
        "nuevas": 1,
        "cambian": 0,
        "sin_cambio": 0,
        "sin_codigo": 1,
        "errores": [],
    }
