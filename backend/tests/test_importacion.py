from dataclasses import asdict
from pathlib import Path

from app.services.clasificacion import ReglaGrupo, cargar_reglas_grupos
from app.services.importacion import (
    ProductoPreparado,
    ReglasImportacion,
    preparar_producto,
)
from app.services.lectura import FilaProducto, leer_productos

DEMO = Path(__file__).resolve().parents[2] / "scripts" / "demo"
SIGLAS_PROVEEDOR = ["KTL", "MXR", "DSN"]  # inventadas; las reales van en el .env

REGLAS = ReglasImportacion(
    marcas=["Oatey", "Pavco", "Truper"],
    grupos=[
        ReglaGrupo("Adhesivos y cintas", {"pegamentos"}, ["pegamento"]),
        ReglaGrupo("Tubería", set(), ["union", "tubo"]),
        ReglaGrupo("Limpieza", set(), ["balde"]),
    ],
    abreviaturas={"pegam": "pegamento", "gl": "galon", "pint": "pintura"},
    sinonimos={"empalme": "union"},
    palabras_proveedor=SIGLAS_PROVEEDOR,
)


def test_producto_completo() -> None:
    fila = FilaProducto(7, "T3010", None, "PEGAM PARA PVC 1/16 GL OATEY KTL")

    assert preparar_producto(fila, REGLAS) == ProductoPreparado(
        codigo_taqini="T3010",
        nombre_original="PEGAM PARA PVC 1/16 GL OATEY",
        nombre_mostrar="Pegamento para PVC 1/16 galón Oatey",
        categoria_origen=None,
        grupo="Adhesivos y cintas",
        marca="Oatey",
        texto_normalizado="pegamento para pvc 1/16 galon oatey",
    )


def test_sin_marca_y_con_proveedor_en_medio() -> None:
    producto = preparar_producto(FilaProducto(3, "M1", None, "BALDE MXR 12 LT"), REGLAS)

    assert producto.marca is None
    assert producto.grupo == "Limpieza"
    assert producto.nombre_original == "BALDE 12 LT"
    assert producto.nombre_mostrar == "Balde 12 lt"


def test_sinonimo_sirve_para_buscar_pero_no_cambia_el_nombre() -> None:
    producto = preparar_producto(
        FilaProducto(2, "M2", None, "EMPALME PVC 1/2''"), REGLAS
    )

    assert producto.nombre_mostrar == 'Empalme PVC 1/2"'
    assert producto.texto_normalizado == "union pvc 1/2"
    assert producto.grupo == "Tubería"


def test_ninguna_columna_guarda_siglas_de_proveedor() -> None:
    """Los 200 productos de la demo: ninguna columna contiene KTL, MXR ni DSN."""
    reglas = ReglasImportacion(
        marcas=["Truper", "Pretul", "Pavco", "Nicoll", "C&A", "CPP", "Philips"],
        grupos=cargar_reglas_grupos(DEMO / "grupos.json"),
        abreviaturas={"torn": "tornillo", "pint": "pintura", "pegam": "pegamento"},
        palabras_proveedor=SIGLAS_PROVEEDOR,
    )
    filas = leer_productos(DEMO / "productos_ficticios.csv").filas

    for fila in filas:
        producto = preparar_producto(fila, reglas)
        # asdict convierte el dataclass en diccionario: {"codigo_taqini": ..., ...}
        for columna, valor in asdict(producto).items():
            palabras = str(valor).upper().split()
            assert not set(palabras) & set(SIGLAS_PROVEEDOR), (columna, valor)
