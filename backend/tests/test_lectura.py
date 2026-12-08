import csv
from pathlib import Path

import pytest
from openpyxl import Workbook

from app.services.lectura import ErrorFila, FilaProducto, leer_productos

RAIZ = Path(__file__).resolve().parents[2]
CSV_DEMO = RAIZ / "scripts" / "demo" / "productos_ficticios.csv"
ENCABEZADOS = [
    "#", "Código", "Tipo Art.", "Categoría", "Artículo", "Cantidad", "Importe", ""
]  # fmt: skip


def crear_csv(ruta: Path, filas: list[list[str]]) -> Path:
    with ruta.open("w", encoding="utf-8-sig", newline="") as archivo:
        csv.writer(archivo).writerows([ENCABEZADOS, *filas])
    return ruta


def crear_excel(ruta: Path, filas: list[list[object]]) -> Path:
    """Excel como el real: un título en la fila 1 y los encabezados en la 2."""
    libro = Workbook()
    hoja = libro.active
    hoja.append(["Reporte de ventas por artículo"])
    hoja.append(ENCABEZADOS)
    for fila in filas:
        hoja.append(fila)
    libro.save(ruta)
    return ruta


# tmp_path es una carpeta temporal que pytest crea para cada prueba y luego borra.
def test_csv_se_queda_solo_con_las_columnas_permitidas(tmp_path: Path) -> None:
    ruta = crear_csv(
        tmp_path / "export.csv",
        [
            [
                "1",
                "013951",
                "PRODUCTO",
                "TUBERIAS",
                "TUBO PVC 3/4''",
                "25",
                "312.50",
                "Ventas",
            ]
        ],
    )
    resultado = leer_productos(ruta)

    assert resultado.filas == [FilaProducto(2, "013951", "TUBERIAS", "TUBO PVC 3/4''")]
    assert resultado.errores == []
    # Ni cantidad ni importe existen en la fila leída.
    assert set(vars(resultado.filas[0])) == {
        "numero_fila", "codigo", "categoria", "articulo"
    }  # fmt: skip


def test_excel_con_titulo_y_codigos_guardados_como_numero(tmp_path: Path) -> None:
    ruta = crear_excel(
        tmp_path / "export.xlsx",
        [
            [1, "013951", "PRODUCTO", "TUBERIAS", "TUBO PVC 3/4''", 3, 10.5, "Ventas"],
            [
                2,
                7750123456789,
                "PRODUCTO",
                "PINTURAS",
                "PINT LATEX BCO",
                1,
                50,
                "Ventas",
            ],
            [3, 7750123456788.0, "PRODUCTO", None, "CINTA TEFLON", 2, 4, "Ventas"],
        ],
    )
    resultado = leer_productos(ruta)

    # Encabezados en la fila 2, así que los datos empiezan en la 3.
    assert [f.numero_fila for f in resultado.filas] == [3, 4, 5]
    assert [f.codigo for f in resultado.filas] == [
        "013951", "7750123456789", "7750123456788"
    ]  # fmt: skip
    assert resultado.filas[2].categoria is None


def test_filas_con_errores(tmp_path: Path) -> None:
    ruta = crear_csv(
        tmp_path / "export.csv",
        [
            ["1", "M4821", "PRODUCTO", "", "TORN 8 X 1''", "1", "1", "Ventas"],
            ["2", "", "PRODUCTO", "", "SIN CODIGO", "1", "1", "Ventas"],
            ["3", "M9999", "PRODUCTO", "", "", "1", "1", "Ventas"],
            ["4", "M4821", "PRODUCTO", "", "OTRO NOMBRE", "1", "1", "Ventas"],
        ],
    )
    resultado = leer_productos(ruta)

    assert [f.codigo for f in resultado.filas] == ["M4821"]
    assert resultado.filas[0].categoria is None
    assert resultado.errores == [
        ErrorFila(3, "falta el código"),
        ErrorFila(4, "falta el artículo"),
        ErrorFila(5, "código M4821 repetido (ya está en la fila 2)"),
    ]


def test_filas_vacias_se_saltan_sin_error(tmp_path: Path) -> None:
    ruta = crear_csv(
        tmp_path / "export.csv",
        [
            ["", "", "", "", "", "", "", ""],
            ["", "", "", "", "", "", "999.00", ""],
            ["1", "P1944", "PRODUCTO", "CINTAS", "CINTA MASKING", "1", "1", "Ventas"],
        ],
    )
    resultado = leer_productos(ruta)

    assert [f.codigo for f in resultado.filas] == ["P1944"]
    assert resultado.errores == []


def test_formato_no_soportado(tmp_path: Path) -> None:
    ruta = tmp_path / "export.txt"
    ruta.write_text("hola")
    # pytest.raises: la prueba pasa solo si se lanza ese error.
    with pytest.raises(ValueError, match="Formato no soportado"):
        leer_productos(ruta)


def test_archivo_sin_encabezados(tmp_path: Path) -> None:
    ruta = tmp_path / "export.csv"
    ruta.write_text("a,b,c\n1,2,3\n", encoding="utf-8")
    with pytest.raises(ValueError, match="encabezados"):
        leer_productos(ruta)


def test_csv_de_la_demo_se_lee_completo() -> None:
    resultado = leer_productos(CSV_DEMO)

    assert len(resultado.filas) == 200
    assert resultado.errores == []
    assert resultado.filas[0].codigo == "2059334947453"
