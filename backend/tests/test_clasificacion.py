from pathlib import Path

import pytest

from app.services.clasificacion import (
    GRUPO_POR_DEFECTO,
    ReglaGrupo,
    asignar_grupo,
    cargar_reglas_grupos,
    detectar_marca,
)
from app.services.lectura import leer_productos

DEMO = Path(__file__).resolve().parents[2] / "scripts" / "demo"

# Como llegará de la tabla marca.
MARCAS = ["Truper", "Pretul", "Pavco", "C&A", "Nicoll", "Forte", "CPP", "Pegafan"]


@pytest.mark.parametrize(
    ("articulo", "esperado"),
    [
        ("UNION   3/4'' MIXTA PAVCO PVC ASS", "Pavco"),
        ("CINTA MASKING 3/4'' PEGAFAN", "Pegafan"),
        ("LLAVE  DE PASO 1'' C&A", "C&A"),
        ("PINT LATEX BCO GL CPP", "CPP"),
        # Con sigla de proveedor después de la marca.
        ("CANDADO 40MM FORTE KTL", "Forte"),
        # Mayúsculas y minúsculas dan igual.
        ("martillo 16 oz truper", "Truper"),
        # Dos marcas: gana la de más a la derecha.
        ("ADAPTADOR TRUPER PARA MANGUERA PRETUL", "Pretul"),
        # Sin marca conocida.
        ("BALDE 12 LITROS", None),
        # La marca dentro de otra palabra no cuenta.
        ("CERRADURA CONFORTE", None),
    ],
)
def test_detectar_marca(articulo: str, esperado: str | None) -> None:
    assert detectar_marca(articulo, MARCAS) == esperado


def test_sin_lista_de_marcas() -> None:
    assert detectar_marca("MARTILLO TRUPER", []) is None


# Reglas pequeñas escritas a mano, independientes del JSON de la demo.
REGLAS = [
    ReglaGrupo("Tubería", {"tuberias"}, ["tubo", "pvc", "llave de paso"]),
    ReglaGrupo("Adhesivos", {"pegamentos"}, ["pegamento", "cinta"]),
    ReglaGrupo("Herramientas", {"herramientas manuales"}, ["martillo", "llave"]),
    ReglaGrupo("Electricidad", {"iluminacion"}, ["foco"]),
]


@pytest.mark.parametrize(
    ("categoria", "articulo", "esperado"),
    [
        # 1. Por categoría, sin importar mayúsculas ni tildes.
        ("TUBERIAS", "LO QUE SEA", "Tubería"),
        ("Iluminación", "LO QUE SEA", "Electricidad"),
        # 2. Sin categoría (o categoría desconocida): por palabras del nombre.
        (None, "FOCO LED 9W", "Electricidad"),
        ("CATEGORIA NUEVA", "MARTILLO 16 OZ", "Herramientas"),
        # Gana la palabra más a la izquierda: "pegamento" va antes que "pvc".
        (None, "PEGAMENTO PARA PVC 1/4 GL", "Adhesivos"),
        # A igual posición, la frase más larga: "llave de paso" gana a "llave".
        (None, "LLAVE DE PASO 1/2''", "Tubería"),
        (None, "LLAVE FRANCESA 8''", "Herramientas"),
        # 3. Nada encaja.
        (None, "PRODUCTO RARO XYZ", GRUPO_POR_DEFECTO),
    ],
)
def test_asignar_grupo(categoria: str | None, articulo: str, esperado: str) -> None:
    assert asignar_grupo(categoria, articulo, REGLAS) == esperado


def test_asignar_grupo_entiende_abreviaturas() -> None:
    reglas = [ReglaGrupo("Tornillos", set(), ["tornillo"])]
    assert asignar_grupo(None, "TORN 8 X 1''", reglas) == GRUPO_POR_DEFECTO
    assert asignar_grupo(None, "TORN 8 X 1''", reglas, {"torn": "tornillo"}) == (
        "Tornillos"
    )


def test_ningun_producto_de_la_demo_queda_en_otros() -> None:
    """Con el JSON de la demo, cada producto (con o sin categoría) tiene grupo."""
    reglas = cargar_reglas_grupos(DEMO / "grupos.json")
    abreviaturas = {"torn": "tornillo", "pint": "pintura", "pegam": "pegamento"}
    abreviaturas["desatorad"] = "desatorador"

    assert len(reglas) == 11
    for fila in leer_productos(DEMO / "productos_ficticios.csv").filas:
        grupo = asignar_grupo(fila.categoria, fila.articulo, reglas, abreviaturas)
        assert grupo != GRUPO_POR_DEFECTO, fila.articulo


def test_gana_la_palabra_mas_larga_aunque_este_en_otro_grupo() -> None:
    # "llave" y "llave de paso" empiezan en el mismo lugar del nombre.
    reglas = [
        ReglaGrupo("Herramientas", set(), ["llave", "llave mixta"]),
        ReglaGrupo("Grifería", set(), ["paso", "llave de paso"]),
    ]
    assert asignar_grupo(None, "LLAVE DE PASO 1/2", reglas) == "Grifería"
    assert asignar_grupo(None, "LLAVE MIXTA 10 MM", reglas) == "Herramientas"


def test_regla_sin_palabras_no_atrapa_todo() -> None:
    # Un patrón vacío coincidiría con cualquier nombre.
    reglas = [ReglaGrupo("Cerrajería", {"candado"}, [])]
    assert asignar_grupo(None, "BALDE 20 LT", reglas) == GRUPO_POR_DEFECTO
