"""Login del admin, sin internet ni Supabase: los tests crean su propio par de
claves (privada para firmar tokens falsos, pública para verificarlos)."""

import time
from collections.abc import Iterator
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient

from app import autenticacion
from app.main import app

SUPABASE_URL = "https://proyecto-prueba.supabase.co"
ADMIN = "admin@ejemplo.com"

# ES256 = curva elíptica P-256, la misma que usa el proyecto de Supabase.
CLAVE_PRIVADA = ec.generate_private_key(ec.SECP256R1())
OTRA_CLAVE_PRIVADA = ec.generate_private_key(ec.SECP256R1())

cliente = TestClient(app)


@pytest.fixture(autouse=True)
def entorno(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """autouse: se aplica solo a todas las pruebas de este archivo."""
    monkeypatch.setenv("SUPABASE_URL", SUPABASE_URL)
    monkeypatch.setenv("ADMIN_EMAIL", ADMIN)
    # En vez de descargar la clave pública de Supabase, usar la de la prueba.
    monkeypatch.setattr(
        autenticacion, "clave_publica", lambda token: CLAVE_PRIVADA.public_key()
    )
    yield


def token(clave: Any = CLAVE_PRIVADA, **cambios: Any) -> str:
    """Un token como los de Supabase; con **cambios se altera un dato."""
    datos = {
        "sub": "11111111-2222-3333-4444-555555555555",
        "email": ADMIN,
        "aud": "authenticated",
        "iss": f"{SUPABASE_URL}/auth/v1",
        "exp": int(time.time()) + 3600,  # vence en 1 hora
        **cambios,
    }
    return jwt.encode(datos, clave, algorithm="ES256")


def pedir_yo(token_: str | None) -> Any:
    cabeceras = {"Authorization": f"Bearer {token_}"} if token_ else {}
    return cliente.get("/admin/yo", headers=cabeceras)


def test_admin_con_token_valido() -> None:
    respuesta = pedir_yo(token())

    assert respuesta.status_code == 200
    assert respuesta.json() == {"email": ADMIN}


def test_correo_del_admin_sin_importar_mayusculas() -> None:
    assert pedir_yo(token(email="Admin@Ejemplo.com")).status_code == 200


def test_sin_token_da_401() -> None:
    respuesta = pedir_yo(None)

    assert respuesta.status_code == 401
    assert respuesta.headers["www-authenticate"] == "Bearer"


def test_token_que_no_es_jwt_da_401() -> None:
    assert pedir_yo("esto-no-es-un-token").status_code == 401


def test_firma_falsa_da_401() -> None:
    # Firmado con otra clave: alguien que no es Supabase fabricó el token.
    assert pedir_yo(token(clave=OTRA_CLAVE_PRIVADA)).status_code == 401


def test_token_vencido_da_401() -> None:
    assert pedir_yo(token(exp=int(time.time()) - 60)).status_code == 401


def test_token_de_usuario_anonimo_da_401() -> None:
    assert pedir_yo(token(aud="anon")).status_code == 401


def test_token_de_otro_proyecto_da_401() -> None:
    otro = "https://otro-proyecto.supabase.co/auth/v1"
    assert pedir_yo(token(iss=otro)).status_code == 401


def test_otro_correo_da_403() -> None:
    respuesta = pedir_yo(token(email="vendedor@ejemplo.com"))

    assert respuesta.status_code == 403  # sesión válida, pero no es el admin


def test_sin_admin_configurado_nadie_entra(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ADMIN_EMAIL")
    assert pedir_yo(token()).status_code == 403


def test_emisor_esperado_sin_barra_final(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SUPABASE_URL", "https://x.supabase.co/")
    assert autenticacion.emisor_esperado() == "https://x.supabase.co/auth/v1"
