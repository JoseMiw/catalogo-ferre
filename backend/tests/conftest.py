"""Fixtures compartidos: pytest carga este archivo solo y cualquier prueba de la
carpeta puede pedir estos fixtures por su nombre, sin importarlos."""

from collections.abc import Iterator

import pytest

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
