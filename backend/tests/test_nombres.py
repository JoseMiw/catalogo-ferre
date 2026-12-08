from pathlib import Path

import pytest

from app.services.clasificacion import detectar_marca
from app.services.lectura import leer_productos
from app.services.nombres import nombre_para_mostrar

# Solo abreviaturas (como las de la tabla sinonimo con tipo 'abreviatura').
ABREVIATURAS = {
    "torn": "tornillo",
    "pint": "pintura",
    "gl": "galon",
    "bco": "blanco",
    "c/r": "con rosca",
    "und": "unidades",
    "bsa": "bolsa",
}
# Siglas de proveedor INVENTADAS; las reales viven en el .env.
SIGLAS_PROVEEDOR = ["KTL", "MXR", "DSN"]


@pytest.mark.parametrize(
    ("articulo", "marca", "esperado"),
    [
        # El ejemplo de los requisitos (sin "ASS", que no es proveedor).
        ("UNION   3/4'' MIXTA PAVCO PVC", "Pavco", 'Unión 3/4" mixta PVC Pavco'),
        ("PINT LATEX BCO GL CPP", "CPP", "Pintura látex blanco galón CPP"),
        ("TORN AUTORROSCANTE 8 X 1''", None, 'Tornillo autorroscante 8 x 1"'),
        (
            "ADAPTADOR PVC 1/2'' C/R PAVCO",
            "Pavco",
            'Adaptador PVC 1/2" con rosca Pavco',
        ),
        (
            'TUBO PVC DESAGUE 4" X 3M NICOLL',
            "Nicoll",
            'Tubo PVC desagüe 4" x 3M Nicoll',
        ),
        # Siglas de proveedor fuera, estén donde estén.
        ("CANDADO 40MM FORTE KTL", "Forte", "Candado 40MM Forte"),
        (
            "FLUORESCENTE LED 36W PHILIPS  MXR",
            "Philips",
            "Fluorescente LED 36W Philips",
        ),
        ('TUBO mxr PVC SAP 1/2" X 5M', None, 'Tubo PVC SAP 1/2" x 5M'),
        # Medidas: un solo tipo de comillas, guion fuera, números intactos.
        ('CLAVO 2-1/2"', None, 'Clavo 2 1/2"'),
        ('AMOLADORA 4 1/2" 750W', None, 'Amoladora 4 1/2" 750W'),
        # La ñ y las tildes que ya venían se conservan.
        ("CAÑO DE BRONCE 1/2''", None, 'Caño de bronce 1/2"'),
        # Sin marca: el nombre queda como está, solo ordenado.
        ("BALDE   12 LITROS", None, "Balde 12 litros"),
    ],
)
def test_nombre_para_mostrar(articulo: str, marca: str | None, esperado: str) -> None:
    resultado = nombre_para_mostrar(
        articulo,
        marca=marca,
        abreviaturas=ABREVIATURAS,
        palabras_a_quitar=SIGLAS_PROVEEDOR,
    )
    assert resultado == esperado


def test_quita_el_codigo_del_mismo_producto() -> None:
    assert nombre_para_mostrar("TUBO PVC 3/4 M8213", codigo="M8213") == "Tubo PVC 3/4"


def test_sin_parametros_opcionales() -> None:
    assert nombre_para_mostrar("MARTILLO  16 OZ") == "Martillo 16 oz"


def test_nombres_de_la_demo_quedan_limpios() -> None:
    """Los 200 productos de la demo: sin siglas, sin '' y sin espacios dobles."""
    csv_demo = Path(__file__).resolve().parents[2] / "scripts" / "demo"
    marcas = ["Truper", "Pretul", "Pavco", "Nicoll", "C&A", "CPP", "Philips", "Forte"]

    for fila in leer_productos(csv_demo / "productos_ficticios.csv").filas:
        nombre = nombre_para_mostrar(
            fila.articulo,
            codigo=fila.codigo,
            marca=detectar_marca(fila.articulo, marcas),
            abreviaturas=ABREVIATURAS,
            palabras_a_quitar=SIGLAS_PROVEEDOR,
        )
        palabras = nombre.upper().split()
        assert not set(palabras) & set(SIGLAS_PROVEEDOR), nombre
        assert "''" not in nombre, nombre
        assert "  " not in nombre, nombre
        assert nombre[0].isupper(), nombre
