import pytest
from fastapi.testclient import TestClient

from app.main import app, leer_origenes_cors

# TestClient "llama" a la API desde las pruebas, sin tener que encenderla.
cliente = TestClient(app)


def test_salud() -> None:
    respuesta = cliente.get("/salud")

    assert respuesta.status_code == 200  # 200 = "OK" en HTTP
    assert respuesta.json() == {"estado": "ok"}


# --- CORS ---------------------------------------------------------------------


def test_cors_permite_el_frontend_local() -> None:
    respuesta = cliente.get("/salud", headers={"Origin": "http://localhost:5173"})

    # Esta cabecera es el "sí, a ti te respondo" que espera el navegador.
    assert respuesta.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_cors_no_permite_otro_sitio() -> None:
    respuesta = cliente.get("/salud", headers={"Origin": "https://otro-sitio.com"})

    assert "access-control-allow-origin" not in respuesta.headers


def test_leer_origenes_cors_varios(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGENES", " http://localhost:5173 , https://x.app ,")
    assert leer_origenes_cors() == ["http://localhost:5173", "https://x.app"]


def test_leer_origenes_cors_por_defecto(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CORS_ORIGENES", raising=False)
    assert leer_origenes_cors() == ["http://localhost:5173"]


def test_cors_permite_guardar_la_vitrina_con_json() -> None:
    # Antes de un PUT con JSON, el navegador pregunta (petición OPTIONS,
    # "preflight") si puede mandar esos encabezados. La API debe decir que sí.
    respuesta = cliente.options(
        "/admin/vitrina",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "PUT",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )

    assert respuesta.status_code == 200
    permitidos = respuesta.headers["access-control-allow-headers"].lower()
    assert "content-type" in permitidos and "authorization" in permitidos
    assert "PUT" in respuesta.headers["access-control-allow-methods"]
