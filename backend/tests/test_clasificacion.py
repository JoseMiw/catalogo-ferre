import pytest

from app.services.clasificacion import detectar_marca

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
