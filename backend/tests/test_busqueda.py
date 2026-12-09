from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routers import busqueda as router_busqueda
from app.services.busqueda import ResultadoBusqueda, preparar_parametros

# --- El servicio (sin base de datos) -----------------------------------------


def test_preparar_parametros_normaliza_el_texto_pero_no_el_codigo() -> None:
    parametros = preparar_parametros("Empalme de ¾", {"empalme": "union"}, 20)

    assert parametros["texto"] == "union de 3/4"
    assert parametros["codigo"] == "EMPALME DE ¾"
    assert parametros["limite"] == 20
    assert parametros["grupo_id"] is None
    assert parametros["marca_id"] is None


def test_preparar_parametros_codigo_en_mayusculas() -> None:
    assert preparar_parametros("  m2537 ", {}, 20)["codigo"] == "M2537"


def test_preparar_parametros_con_filtros() -> None:
    parametros = preparar_parametros("tubo", {}, 20, grupo_id=3, marca_id=7)
    assert (parametros["grupo_id"], parametros["marca_id"]) == (3, 7)


# --- El endpoint (con la base y el servicio reemplazados) --------------------

PRODUCTO = {
    "id": 1,
    "codigo": "M2537",
    "nombre": 'Tubo PVC SAP 3/4" x 5M Pavco',
    "imagen_url": None,
    "grupo": "Tubería y gasfitería",
    "marca": "Pavco",
}

# (consulta, limite, grupo_id, marca_id) de cada llamada al servicio.
Llamada = tuple[str, int, int | None, int | None]


@pytest.fixture
def llamadas(
    monkeypatch: pytest.MonkeyPatch, sin_base_de_datos: None
) -> Iterator[list[Llamada]]:
    """Reemplaza el servicio y guarda con qué se lo llamó.

    Un fixture prepara algo antes de la prueba (antes del yield) y lo deshace
    después. sin_base_de_datos viene de conftest.py.
    """
    registro: list[Llamada] = []

    def buscar_falso(
        conexion: None,
        consulta: str,
        limite: int,
        grupo_id: int | None = None,
        marca_id: int | None = None,
    ) -> ResultadoBusqueda:
        registro.append((consulta, limite, grupo_id, marca_id))
        return ResultadoBusqueda(consulta="tubo de 3/4", productos=[PRODUCTO])

    # monkeypatch cambia buscar_productos solo durante esta prueba.
    monkeypatch.setattr(router_busqueda, "buscar_productos", buscar_falso)
    yield registro


cliente = TestClient(app)


def test_buscar_devuelve_consulta_y_resultados(llamadas: list[Llamada]) -> None:
    respuesta = cliente.get("/buscar", params={"q": "Tubo de ¾"})

    assert respuesta.status_code == 200
    assert respuesta.json() == {"consulta": "tubo de 3/4", "resultados": [PRODUCTO]}
    assert llamadas == [("Tubo de ¾", 20, None, None)]  # límite por defecto: 20


def test_buscar_con_limite_y_filtros(llamadas: list[Llamada]) -> None:
    params = {"q": "brocha", "limite": 5, "grupo_id": 3, "marca_id": 7}
    cliente.get("/buscar", params=params)

    assert llamadas == [("brocha", 5, 3, 7)]


@pytest.mark.parametrize(
    "params",
    [
        {},  # sin q
        {"q": ""},  # q vacía
        {"q": "x" * 101},  # q demasiado larga
        {"q": "tubo", "limite": 0},
        {"q": "tubo", "limite": 51},
        {"q": "tubo", "grupo_id": 0},
        {"q": "tubo", "marca_id": "abc"},
    ],
)
def test_parametros_invalidos_dan_422(llamadas: list[Llamada], params: dict) -> None:
    respuesta = cliente.get("/buscar", params=params)

    assert respuesta.status_code == 422  # 422 = datos inválidos
    assert llamadas == []  # el servicio ni se llamó
