"""Cruce Taqini-SAYGE por nombre (productos y códigos inventados)."""

import pytest

from app.services.cruce import (
    Cruce,
    Estado,
    ProductoSayge,
    codigo_compartido,
    completar_codigo,
    cruzar,
    leer_sayge,
)


def cruzar_uno(nombre: str, *sayge: tuple[str, str]) -> Cruce:
    """Cruza un solo producto contra una lista corta de SAYGE."""
    productos = [ProductoSayge(codigo, texto) for codigo, texto in sayge]
    return cruzar([("T1", nombre)], productos, ["KTL"])[0]


@pytest.mark.parametrize(
    ("codigo", "esperado", "con_aviso"),
    [
        ("1234", "01234", False),
        ("17539", "17539", False),
        ("1010746", "1010746", False),
        ("123456", "123456", True),
        ("A12", "A12", True),
    ],
)
def test_completa_los_ceros(codigo: str, esperado: str, con_aviso: bool) -> None:
    resultado, aviso = completar_codigo(codigo)
    assert resultado == esperado
    assert (aviso is not None) == con_aviso


def test_lee_sin_encabezado_y_junta_repetidos() -> None:
    filas = [(1234.0, "CODO 1/2"), (1234, "CODO  1/2"), (None, None), (99, None)]
    productos, errores = leer_sayge(filas)
    assert productos == [ProductoSayge("01234", "CODO 1/2")]
    assert [e.numero_fila for e in errores] == [4]


@pytest.mark.parametrize(
    ("taqini", "sayge"),
    [
        ("ALICATE PUNTA 5'' ACME 99311 H3", 'ALICATE PUNTA 5"  ACME 99311 H3'),
        ("ALICATE PUNTA 5'' ACME 99311 H3", 'ALICATE PUNTA 5" ACME 99311 H'),
        ("TORN DRYWALL 6X1 NEGRO", "TORN DRYWALL NEGRO 6 X 1"),
        ("MASILLA PARED 1KG KTL25", "MASILLA PARED 1 KG"),
        ("CERRADURA SOBREPONER ACME 240", "CERADURA SOBREPONER ACME 240"),
    ],
)
def test_seguro(taqini: str, sayge: str) -> None:
    cruce = cruzar_uno(taqini, ("11111", sayge))
    assert cruce.estado is Estado.SEGURO
    assert cruce.candidatos[0].sayge.codigo == "11111"


@pytest.mark.parametrize(
    ("taqini", "sayge"),
    [
        ("TUBO PVC AGUA 1/2 ACME", "TUBO PVC AGUA 3/4 ACME"),
        ("TUBO PVC AGUA 1 1/2 ACME", "TUBO PVC AGUA 1 1/4 ACME"),
        ("MARTILLO CARPINTERO", "PEGAMENTO AZUL"),
    ],
)
def test_sin_pareja(taqini: str, sayge: str) -> None:
    assert cruzar_uno(taqini, ("11111", sayge)).estado is Estado.SIN_PAREJA


@pytest.mark.parametrize(
    ("taqini", "sayge"),
    [
        # Muy parecidos, pero son productos distintos.
        (
            "ESMALTE SINTETICO BRILLANTE ROJO 1/4",
            "ESMALTE SINTETICO BRILLANTE AZUL 1/4",
        ),
        ("CHAPA INTERIOR DERECHA ACME 240", "CHAPA EXTERIOR DERECHA ACME 240"),
        ("PERNO HEXAGONAL ACERO M6", "PERNO HEXAGONAL ACERO M8"),
        # Falta un dato en uno de los dos.
        ("ALICATE PUNTA ACME 99311", "ALICATE PUNTA 5 ACME 99311"),
        ("LLAVE FRANCESA CROMADA ACME 8", "LLAVE FRANCESA CROMADA ACME"),
    ],
)
def test_dudoso(taqini: str, sayge: str) -> None:
    cruce = cruzar_uno(taqini, ("11111", sayge))
    assert cruce.estado is Estado.DUDOSO
    assert cruce.candidatos[0].motivo


def test_mismo_nombre_con_dos_codigos_es_dudoso() -> None:
    cruce = cruzar_uno(
        "CODO PVC 1/2", ("11111", "CODO PVC 1/2"), ("22222", "CODO PVC 1/2")
    )
    assert cruce.estado is Estado.DUDOSO
    assert len(cruce.candidatos) == 2


def test_un_codigo_sayge_para_dos_productos_es_dudoso() -> None:
    taqini = [("T1", "CODO PVC 1/2"), ("T2", "CODO  PVC 1/2''")]
    cruces = cruzar(taqini, [ProductoSayge("11111", "CODO PVC 1/2")], [])
    assert [c.estado for c in cruces] == [Estado.DUDOSO, Estado.DUDOSO]


def test_codigo_con_largo_raro_es_dudoso() -> None:
    productos, _ = leer_sayge([("123456", "CODO PVC 1/2")])
    cruce = cruzar([("T1", "CODO PVC 1/2")], productos, [])[0]
    assert cruce.estado is Estado.DUDOSO


# --- El código Taqini ya es el de SAYGE ---------------------------------------


@pytest.mark.parametrize(
    ("codigo", "esperado"),
    [
        ("013999", "13999"),
        ("13999", "13999"),
        ("M4999", None),
        ("113999", None),
        ("0409999046340", None),
    ],
)
def test_codigo_compartido(codigo: str, esperado: str | None) -> None:
    assert codigo_compartido(codigo) == esperado


def cruzar_con_codigo(nombre: str, *sayge: tuple[str, str]) -> Cruce:
    productos = [ProductoSayge(codigo, texto) for codigo, texto in sayge]
    return cruzar([("013999", nombre)], productos, [])[0]


def test_mismo_codigo_acepta_un_nombre_menos_parecido() -> None:
    nombre, otro = "LLAVE PASO BRONCE 1/2 ACME", "LLAVE DE PASO 1/2 ACME PESADA"
    assert cruzar_uno(nombre, ("13999", otro)).estado is not Estado.SEGURO
    assert cruzar_con_codigo(nombre, ("13999", otro)).estado is Estado.SEGURO


@pytest.mark.parametrize("otro", ["PEGAMENTO AZUL", "CODO PVC AGUA 3/4"])
def test_mismo_codigo_pero_otro_producto_es_dudoso(otro: str) -> None:
    cruce = cruzar_con_codigo("CODO PVC AGUA 1/2", ("13999", otro))
    assert cruce.estado is Estado.DUDOSO


def test_codigo_y_nombre_se_contradicen() -> None:
    cruce = cruzar_con_codigo(
        "CODO PVC 1/2", ("13999", "PEGAMENTO AZUL"), ("22222", "CODO PVC 1/2")
    )
    assert cruce.estado is Estado.DUDOSO
    assert {c.sayge.codigo for c in cruce.candidatos} == {"13999", "22222"}


def test_el_codigo_desempata_nombres_iguales() -> None:
    cruce = cruzar_con_codigo(
        "CODO PVC 1/2", ("22222", "CODO PVC 1/2"), ("13999", "CODO PVC 1/2")
    )
    assert cruce.estado is Estado.SEGURO
    assert cruce.candidatos[0].sayge.codigo == "13999"


def test_si_dos_productos_piden_el_codigo_gana_el_que_ya_lo_tiene() -> None:
    taqini = [("M4999", "CODO PVC 1/2"), ("013999", "CODO PVC 1/2")]
    cruces = cruzar(taqini, [ProductoSayge("13999", "CODO PVC 1/2")], [])
    assert [c.estado for c in cruces] == [Estado.DUDOSO, Estado.SEGURO]
