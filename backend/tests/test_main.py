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
