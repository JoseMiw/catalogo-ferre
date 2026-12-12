"""Vitrina: validación de la lista (lógica pura) y endpoints con el servicio
reemplazado (sin base de datos). El SQL se prueba contra la base de la demo."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routers import vitrina as router_vitrina
from app.services import vitrina

cliente = TestClient(app)


# --- validar_ids ---------------------------------------------------------------


def test_lista_valida_no_lanza_error() -> None:
    vitrina.validar_ids([3, 1, 2])
    vitrina.validar_ids([])  # vacía: deja la vitrina sin productos


def test_mas_de_50_productos() -> None:
    with pytest.raises(vitrina.VitrinaInvalida, match="hasta 50"):
        vitrina.validar_ids(list(range(1, 52)))


def test_productos_repetidos() -> None:
    with pytest.raises(vitrina.VitrinaInvalida, match="repetidos"):
        vitrina.validar_ids([4, 7, 4])


# --- PUT /admin/vitrina --------------------------------------------------------


def test_guardar_sin_login_responde_401() -> None:
    assert cliente.put("/admin/vitrina", json={"ids": [1]}).status_code == 401


def test_guardar_respeta_el_orden(
    sin_base_de_datos: None,
    cabeceras_admin: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recibidos: list[list[int]] = []
    monkeypatch.setattr(
        vitrina, "guardar_vitrina", lambda conexion, ids: recibidos.append(ids)
    )

    respuesta = cliente.put(
        "/admin/vitrina", json={"ids": [12, 7, 33]}, headers=cabeceras_admin
    )

    assert respuesta.status_code == 204  # 204: salió bien y no hay nada que devolver
    assert recibidos == [[12, 7, 33]]


def test_guardar_lista_invalida_responde_400(
    sin_base_de_datos: None, cabeceras_admin: dict[str, str]
) -> None:
    # validar_ids corre antes de tocar la base: no hace falta reemplazar nada.
    respuesta = cliente.put(
        "/admin/vitrina", json={"ids": [5, 5]}, headers=cabeceras_admin
    )

    assert respuesta.status_code == 400
    assert respuesta.json()["detail"] == "Hay productos repetidos en la vitrina."


def test_guardar_ids_que_no_existen_responde_400(
    sin_base_de_datos: None,
    cabeceras_admin: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fallar(conexion: Any, ids: list[int]) -> None:
        raise vitrina.VitrinaInvalida("No existen los productos: [999].")

    monkeypatch.setattr(vitrina, "guardar_vitrina", fallar)

    respuesta = cliente.put(
        "/admin/vitrina", json={"ids": [999]}, headers=cabeceras_admin
    )

    assert respuesta.status_code == 400
    assert "999" in respuesta.json()["detail"]


# --- GET /vitrina (pública) ----------------------------------------------------


def test_vitrina_publica_sin_login_y_en_orden(
    sin_base_de_datos: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    productos = [
        {
            "id": 7,
            "codigo": "S-10003",
            "nombre": 'Llave de paso 1"',
            "imagen_url": None,
            "grupo": "Tubería y gasfitería",
            "marca": "C&A",
        },
        {
            "id": 2,
            "codigo": "T1139",
            "nombre": "Martillo 20 oz",
            "imagen_url": "https://x/m.webp",
            "grupo": "Herramientas manuales",
            "marca": "Pretul",
        },
    ]
    monkeypatch.setattr(router_vitrina, "listar_vitrina", lambda conexion: productos)

    respuesta = cliente.get("/vitrina")

    assert respuesta.status_code == 200
    assert [p["id"] for p in respuesta.json()] == [7, 2]
