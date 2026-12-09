import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routers import catalogo as router_catalogo

cliente = TestClient(app)

GRUPOS = [
    {"id": 3, "nombre": "Pinturas", "imagen_url": None, "cantidad": 21},
    {"id": 1, "nombre": "Otros", "imagen_url": None, "cantidad": 2},
]
MARCAS = [{"id": 9, "nombre": "CPP", "cantidad": 8}]


@pytest.fixture
def grupos_pedidos(
    monkeypatch: pytest.MonkeyPatch, sin_base_de_datos: None
) -> list[int | None]:
    """Reemplaza los servicios; devuelve los grupo_id con que se pidieron marcas."""
    pedidos: list[int | None] = []

    def marcas_falsas(conexion: None, grupo_id: int | None = None) -> list[dict]:
        pedidos.append(grupo_id)
        return MARCAS

    monkeypatch.setattr(router_catalogo, "listar_grupos", lambda conexion: GRUPOS)
    monkeypatch.setattr(router_catalogo, "listar_marcas", marcas_falsas)
    return pedidos


def test_grupos(grupos_pedidos: list[int | None]) -> None:
    respuesta = cliente.get("/grupos")

    assert respuesta.status_code == 200
    assert respuesta.json() == GRUPOS


def test_marcas_sin_y_con_grupo(grupos_pedidos: list[int | None]) -> None:
    assert cliente.get("/marcas").json() == MARCAS
    assert cliente.get("/marcas", params={"grupo_id": 3}).json() == MARCAS
    assert grupos_pedidos == [None, 3]


def test_marcas_con_grupo_invalido(grupos_pedidos: list[int | None]) -> None:
    assert cliente.get("/marcas", params={"grupo_id": 0}).status_code == 422
    assert grupos_pedidos == []
