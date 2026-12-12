"""Fixtures compartidos: pytest carga este archivo solo y cualquier prueba de la
carpeta puede pedir estos fixtures por su nombre, sin importarlos."""

import time
from collections.abc import Iterator

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec

from app import autenticacion
from app.db import obtener_conexion
from app.main import app


def _conexion_falsa() -> Iterator[None]:
    yield None  # los servicios falsos de las pruebas no la usan


@pytest.fixture
def sin_base_de_datos() -> Iterator[None]:
    """Reemplaza la conexión real a Supabase durante la prueba."""
    app.dependency_overrides[obtener_conexion] = _conexion_falsa
    yield
    app.dependency_overrides.clear()


# --- Entrar como admin en las pruebas ----------------------------------------
# Un par de claves propio: con la privada se firma un token como los de Supabase,
# y la API verifica con la pública (en vez de descargarla de Supabase).
SUPABASE_URL_PRUEBA = "https://proyecto-prueba.supabase.co"
ADMIN_PRUEBA = "admin@ejemplo.com"
_CLAVE_ADMIN = ec.generate_private_key(ec.SECP256R1())


@pytest.fixture
def cabeceras_admin(monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    """Encabezado "Authorization: Bearer <token>" de un admin válido."""
    monkeypatch.setenv("SUPABASE_URL", SUPABASE_URL_PRUEBA)
    monkeypatch.setenv("ADMIN_EMAIL", ADMIN_PRUEBA)
    monkeypatch.setattr(
        autenticacion, "clave_publica", lambda token: _CLAVE_ADMIN.public_key()
    )
    datos = {
        "sub": "11111111-2222-3333-4444-555555555555",
        "email": ADMIN_PRUEBA,
        "aud": "authenticated",
        "iss": f"{SUPABASE_URL_PRUEBA}/auth/v1",
        "exp": int(time.time()) + 3600,
    }
    return {
        "Authorization": f"Bearer {jwt.encode(datos, _CLAVE_ADMIN, algorithm='ES256')}"
    }
