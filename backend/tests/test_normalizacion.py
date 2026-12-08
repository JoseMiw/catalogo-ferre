import pytest

from app.services.normalizacion import (
    expandir_terminos,
    normalizar_texto,
    quitar_tildes,
)

# Como llegará de la tabla sinonimo. Mayúsculas y tildes a propósito:
# la función debe limpiarlas igual que el texto.
DICCIONARIO = {
    "TORN": "tornillo",
    "pint": "pintura",
    "pegam": "pegamento",
    "desatorad": "desatorador",
    "gl": "galón",
    "bsa": "bolsa",
    "bco": "blanco",
    "c/r": "con rosca",
    "s/t": "sin tapa",
    "p/": "para",
    "empalme": "unión",
}


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("Unión", "Union"),
        ("cañería", "caneria"),
        ("PÚAS", "PUAS"),
        ("sin tildes", "sin tildes"),
    ],
)
def test_quitar_tildes(entrada: str, esperado: str) -> None:
    assert quitar_tildes(entrada) == esperado


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        # Nombres como vienen del export: mayúsculas, espacios dobles, comillas.
        ("UNION   3/4'' MIXTA PAVCO PVC", "union 3/4 mixta pavco pvc"),
        ('TUBO PVC SAP 3/4" X 5M', "tubo pvc sap 3/4 x 5m"),
        ("CLAVO PARA MADERA 2 1/2'' BSA 1KG", "clavo para madera 2 1/2 bsa 1kg"),
        ('AMOLADORA 4 1/2" 750W', "amoladora 4 1/2 750w"),
        ('CLAVO 2-1/2"', "clavo 2 1/2"),
        ("Unión 3/4 pulg.", "union 3/4"),
        ("PEGAMENTO PARA PVC 1/4 GALON", "pegamento para pvc 1/4 galon"),
        # Fracciones de un carácter.
        ("Codo de ¾", "codo de 3/4"),
        ("Llave de paso 1½", "llave de paso 1 1/2"),
        # Decimales: solo se convierten si llevan comillas de pulgada.
        ('Broca 0.25"', "broca 1/4"),
        ("Tubo .75''", "tubo 3/4"),
        ("DESATORADOR LIQUIDO 0.5 LITRO", "desatorador liquido 0.5 litro"),
        # Medidas dichas como en mostrador.
        ("tubo tres cuartos", "tubo 3/4"),
        ("tubo de media", "tubo de 1/2"),
        ("tubo de media pulgada", "tubo de 1/2"),
        ("manguera de una pulgada", "manguera de 1"),
        ("trampa de pulgada y media", "trampa de 1 1/2"),
        ("broca de tres octavos", "broca de 3/8"),
        ("perno cinco octavos", "perno 5/8"),
        ("un cuarto de galon", "1/4 de galon"),
        ("tubo tres cuartos de pulgada", "tubo 3/4"),
        # Palabras que se parecen pero no son medidas: no se tocan.
        ("pieza intermedia", "pieza intermedia"),
        ("caño de bronce", "cano de bronce"),
    ],
)
def test_normalizar_texto(entrada: str, esperado: str) -> None:
    assert normalizar_texto(entrada) == esperado


def test_misma_medida_escrita_de_varias_formas_queda_igual() -> None:
    formas = ['tubo 3/4"', "tubo 3/4''", "tubo ¾", 'tubo 0.75"', "tubo tres cuartos"]
    assert {normalizar_texto(forma) for forma in formas} == {"tubo 3/4"}


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        # Abreviaturas del export.
        ("TORN AUTORROSCANTE 8 X 1''", "tornillo autorroscante 8 x 1"),
        ("PINT LATEX BCO GL CPP", "pintura latex blanco galon cpp"),
        ("PEGAM P/ PVC 1/4 GL", "pegamento para pvc 1/4 galon"),
        ("PEGAM P/PVC", "pegamento para pvc"),
        ("ADAPTADOR PVC 1/2'' C/R", "adaptador pvc 1/2 con rosca"),
        ("BALDE 12 LITROS S/T", "balde 12 litros sin tapa"),
        ("DESATORAD DE JEBE", "desatorador de jebe"),
        # Sinónimo de mostrador, junto con una medida en palabras.
        ("empalme de tres cuartos", "union de 3/4"),
        # Partes de otras palabras: no se tocan.
        ("pintura latex", "pintura latex"),
        ("tornillo drywall", "tornillo drywall"),
        ("PINT ESMALTE GLOSS", "pintura esmalte gloss"),
    ],
)
def test_normalizar_texto_con_diccionario(entrada: str, esperado: str) -> None:
    assert normalizar_texto(entrada, DICCIONARIO) == esperado


def test_sin_diccionario_no_expande() -> None:
    assert normalizar_texto("TORN 1/2''") == "torn 1/2"
    assert expandir_terminos("torn", {}) == "torn"


def test_terminos_largos_tienen_prioridad() -> None:
    diccionario = {"llave": "herramienta", "llave de paso": "valvula"}
    assert expandir_terminos("llave de paso 1/2", diccionario) == "valvula 1/2"
    assert expandir_terminos("llave francesa", diccionario) == "herramienta francesa"


def test_reemplazos_no_se_encadenan() -> None:
    # "empalme" pasa a "union", y ese "union" no vuelve a cambiar a "junta".
    diccionario = {"empalme": "union", "union": "junta"}
    assert expandir_terminos("empalme", diccionario) == "union"
