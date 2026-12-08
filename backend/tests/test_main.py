from fastapi.testclient import TestClient

from app.main import app

# TestClient "llama" a la API desde las pruebas, sin tener que encenderla.
cliente = TestClient(app)


def test_salud() -> None:
    respuesta = cliente.get("/salud")

    assert respuesta.status_code == 200  # 200 = "OK" en HTTP
    assert respuesta.json() == {"estado": "ok"}
