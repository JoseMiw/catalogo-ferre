from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.db import obtener_conexion
from app.main import app
from app.routers import busqueda as router_busqueda
from app.services.busqueda import ResultadoBusqueda, preparar_parametros

# --- El servicio (sin base de datos) -----------------------------------------


def test_preparar_parametros_normaliza_el_texto_pero_no_el_codigo() -> None:
    parametros = preparar_parametros("Empalme de ¾", {"empalme": "union"}, 20)

    assert parametros["texto"] == "union de 3/4"
    assert parametros["codigo"] == "EMPALME DE ¾"
    assert parametros["limite"] == 20


def test_preparar_parametros_codigo_en_mayusculas() -> None:
    assert preparar_parametros("  m2537 ", {}, 20)["codigo"] == "M2537"


# --- El endpoint (con la base y el servicio reemplazados) --------------------

PRODUCTO = {
    "id": 1,
    "codigo": "M2537",
    "nombre": 'Tubo PVC SAP 3/4" x 5M Pavco',
    "imagen_url": None,
    "grupo": "Tubería y gasfitería",
    "marca": "Pavco",
}


def conexion_falsa() -> Iterator[None]:
    yield None  # el servicio falso no la usa


@pytest.fixture
def llamadas(monkeypatch: pytest.MonkeyPatch) -> Iterator[list[tuple[str, int]]]:
    """Reemplaza la base y el servicio; guarda con qué se llamó al servicio.

    Un fixture prepara algo antes de la prueba (antes del yield) y lo deshace
    después (tras el yield). La prueba lo recibe pidiéndolo como parámetro.
    """
    registro: list[tuple[str, int]] = []

    def buscar_falso(conexion: None, consulta: str, limite: int) -> ResultadoBusqueda:
        registro.append((consulta, limite))
        return ResultadoBusqueda(consulta="tubo de 3/4", productos=[PRODUCTO])

    # monkeypatch cambia buscar_productos solo durante esta prueba.
    monkeypatch.setattr(router_busqueda, "buscar_productos", buscar_falso)
    app.dependency_overrides[obtener_conexion] = conexion_falsa
    yield registro
    app.dependency_overrides.clear()


cliente = TestClient(app)


def test_buscar_devuelve_consulta_y_resultados(llamadas: list) -> None:
    respuesta = cliente.get("/buscar", params={"q": "Tubo de ¾"})

    assert respuesta.status_code == 200
    assert respuesta.json() == {"consulta": "tubo de 3/4", "resultados": [PRODUCTO]}
    assert llamadas == [("Tubo de ¾", 20)]  # límite por defecto: 20


def test_buscar_con_limite(llamadas: list) -> None:
    cliente.get("/buscar", params={"q": "tubo", "limite": 5})
    assert llamadas == [("tubo", 5)]


@pytest.mark.parametrize(
    "params",
    [
        {},  # sin q
        {"q": ""},  # q vacía
        {"q": "x" * 101},  # q demasiado larga
        {"q": "tubo", "limite": 0},
        {"q": "tubo", "limite": 51},
    ],
)
def test_parametros_invalidos_dan_422(llamadas: list, params: dict) -> None:
    respuesta = cliente.get("/buscar", params=params)

    assert respuesta.status_code == 422  # 422 = datos inválidos
    assert llamadas == []  # el servicio ni se llamó
