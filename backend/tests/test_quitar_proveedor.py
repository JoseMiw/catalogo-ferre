"""El proveedor nunca se guarda ni se muestra (siglas inventadas: KTL, MXR, ASS)."""

import pytest

from app.services.nombres import quitar_proveedor


@pytest.mark.parametrize(
    ("nombre", "esperado"),
    [
        ("BROCHA 2 KTL", "BROCHA 2"),
        ("MASILLA PARED X 1 KG KTL25", "MASILLA PARED X 1 KG"),
        ("CANDADO 40MM 1234KTL", "CANDADO 40MM"),
        ("CANDADO 40MM 1234ktl12", "CANDADO 40MM"),
        ("TOMA N.E.1234KTL", "TOMA N.E."),
        ("FOCO LEDKTL", "FOCO LED"),
        ("KTL7 CINTA MXR AISLANTE", "CINTA AISLANTE"),
    ],
)
def test_quita_la_sigla_aunque_este_pegada(nombre: str, esperado: str) -> None:
    assert quitar_proveedor(nombre, ["KTL", "MXR"]) == esperado


@pytest.mark.parametrize(
    ("nombre", "esperado"),
    [("CODO 3/4KTL", "CODO 3/4"), ("CABLE 2.5KTL", "CABLE 2.5")],
)
def test_conserva_la_medida_pegada_a_la_sigla(nombre: str, esperado: str) -> None:
    assert quitar_proveedor(nombre, ["KTL"]) == esperado


def test_no_rompe_palabras_que_contienen_la_sigla() -> None:
    assert quitar_proveedor("FIBRA GLASS ASS20", ["ASS"]) == "FIBRA GLASS"
    assert quitar_proveedor("KTLON 1/2", ["KTL"]) == "KTLON 1/2"


def test_sin_siglas_no_cambia_el_nombre() -> None:
    assert quitar_proveedor("TUBO PVC 1/2", ["", " "]) == "TUBO PVC 1/2"
