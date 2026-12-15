from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routers import busqueda as router_busqueda
from app.services.busqueda import (
    ResultadoBusqueda,
    fusionar_rrf,
    ordenar_hibrido,
    preparar_parametros,
)

# --- El servicio (sin base de datos) -----------------------------------------


def test_preparar_parametros_normaliza_el_texto_pero_no_el_codigo() -> None:
    parametros = preparar_parametros("Empalme de ¾", {"empalme": "union"}, 20)

    assert parametros["texto"] == "union de 3/4"
    assert parametros["codigo"] == "EMPALME DE ¾"
    assert parametros["limite"] == 20
    assert parametros["grupo_id"] is None
    assert parametros["marca_id"] is None


def test_preparar_parametros_codigo_en_mayusculas() -> None:
    assert preparar_parametros("  m2537 ", {}, 20)["codigo"] == "M2537"


def test_preparar_parametros_con_filtros() -> None:
    parametros = preparar_parametros("tubo", {}, 20, grupo_id=3, marca_id=7)
    assert (parametros["grupo_id"], parametros["marca_id"]) == (3, 7)


# --- RRF: mezcla de listas por puesto ------------------------------------------


def test_rrf_gana_el_que_sale_arriba_en_las_dos_listas() -> None:
    # 3 no es primero en ninguna, pero está alto en las dos.
    assert fusionar_rrf([[1, 3, 2], [4, 3, 1]])[0] in (1, 3)
    assert fusionar_rrf([[1, 3, 2], [4, 3, 1]]).index(3) < 2


def test_rrf_ejemplo_del_docstring() -> None:
    assert fusionar_rrf([[1, 2, 3], [3, 1]]) == [1, 3, 2]


def test_rrf_incluye_ids_de_una_sola_lista() -> None:
    # "guantes" solo lo encuentra la semántica: igual debe aparecer.
    assert set(fusionar_rrf([[1, 2], [9]])) == {1, 2, 9}


def test_rrf_en_empate_gana_la_primera_lista() -> None:
    # 1 y 2 son primeros en una lista cada uno: empatan, gana el de texto.
    assert fusionar_rrf([[1], [2]]) == [1, 2]


def test_rrf_con_una_lista_vacia_respeta_la_otra() -> None:
    assert fusionar_rrf([[], [5, 4, 3]]) == [5, 4, 3]


def test_rrf_sin_listas() -> None:
    assert fusionar_rrf([]) == []


# --- Orden de la búsqueda híbrida (listas falsas, sin base ni modelo) ----------


def de_texto(
    ident: int,
    *,
    es_codigo: bool = False,
    todas_palabras: bool = False,
    parecido: float = 0.0,
) -> dict[str, object]:
    """Un resultado falso de la búsqueda por texto."""
    return {
        "id": ident,
        "es_codigo": es_codigo,
        "todas_palabras": todas_palabras,
        "parecido": parecido,
    }


def de_semantica(*ids: int) -> list[dict[str, object]]:
    return [{"id": ident} for ident in ids]


def test_hibrido_codigo_exacto_devuelve_solo_ese() -> None:
    texto = [de_texto(7, es_codigo=True), de_texto(8, parecido=0.9)]
    assert ordenar_hibrido(texto, de_semantica(1, 2), True) == [7]


def test_hibrido_si_nombra_un_producto_solo_usa_el_texto() -> None:
    # "tubo 3/4": primero los que tienen todas las palabras (1 y 2), detrás el
    # muy parecido (5); el poco parecido (6) y la semántica (9) no entran.
    texto = [
        de_texto(1, todas_palabras=True),
        de_texto(2, todas_palabras=True),
        de_texto(5, parecido=0.5),
        de_texto(6, parecido=0.3),
    ]
    assert ordenar_hibrido(texto, de_semantica(9, 2, 1), True) == [1, 2, 5]


def test_hibrido_nombra_un_producto_pero_no_en_el_grupo_filtrado() -> None:
    # "tubo de 3/4" con filtro Cerrajería: el texto no encuentra nada en el
    # grupo y la semántica trae candados. Debe quedar vacío, no candados.
    assert ordenar_hibrido([], de_semantica(30, 31, 32), True) == []


def test_hibrido_descripcion_usa_la_semantica() -> None:
    # "para proteger las manos": ningún producto tiene todas las palabras.
    assert ordenar_hibrido([], de_semantica(4, 8), False) == [4, 8]


def test_hibrido_ignora_el_ruido_poco_parecido() -> None:
    # "para proteger las manos": 5 se parece solo por "para...".
    texto = [de_texto(5, parecido=0.3)]
    assert ordenar_hibrido(texto, de_semantica(4), False) == [4]


def test_hibrido_mezcla_tipeo_con_semantica() -> None:
    # "candao forte": 3 es muy parecido por letras y la semántica también lo trae.
    texto = [de_texto(3, parecido=0.52), de_texto(6, parecido=0.45)]
    assert ordenar_hibrido(texto, de_semantica(3, 4), False)[0] == 3


def test_hibrido_el_uso_va_delante_y_sin_repetidos() -> None:
    # "para destapar el desagüe": la tabla uso trae 10 y 11; la semántica, 4 y 11.
    orden = ordenar_hibrido([], de_semantica(4, 11), False, de_semantica(10, 11))
    assert orden == [10, 11, 4]


def test_hibrido_si_nombra_un_producto_el_uso_no_entra() -> None:
    texto = [de_texto(1, todas_palabras=True)]
    assert ordenar_hibrido(texto, [], True, de_semantica(10)) == [1]


def test_hibrido_codigo_exacto_le_gana_al_uso() -> None:
    texto = [de_texto(7, es_codigo=True)]
    assert ordenar_hibrido(texto, [], True, de_semantica(10)) == [7]


def test_hibrido_sin_resultados() -> None:
    assert ordenar_hibrido([], [], False) == []


# --- El endpoint (con la base y el servicio reemplazados) --------------------

PRODUCTO = {
    "id": 1,
    "codigo": "M2537",
    "nombre": 'Tubo PVC SAP 3/4" x 5M Pavco',
    "imagen_url": None,
    "imagen_grande_url": None,
    "grupo": "Tubería y gasfitería",
    "marca": "Pavco",
}

# (consulta, limite, grupo_id, marca_id) de cada llamada al servicio.
Llamada = tuple[str, int, int | None, int | None]


@pytest.fixture
def llamadas(
    monkeypatch: pytest.MonkeyPatch, sin_base_de_datos: None
) -> Iterator[list[Llamada]]:
    """Reemplaza el servicio y guarda con qué se lo llamó.

    Un fixture prepara algo antes de la prueba (antes del yield) y lo deshace
    después. sin_base_de_datos viene de conftest.py.
    """
    registro: list[Llamada] = []

    def buscar_falso(
        conexion: None,
        consulta: str,
        limite: int,
        grupo_id: int | None = None,
        marca_id: int | None = None,
    ) -> ResultadoBusqueda:
        registro.append((consulta, limite, grupo_id, marca_id))
        return ResultadoBusqueda(consulta="tubo de 3/4", productos=[PRODUCTO])

    # monkeypatch cambia buscar_hibrida solo durante esta prueba: así no se usa
    # ni la base ni el modelo de IA.
    monkeypatch.setattr(router_busqueda, "buscar_hibrida", buscar_falso)
    yield registro


cliente = TestClient(app)


def test_buscar_devuelve_consulta_y_resultados(llamadas: list[Llamada]) -> None:
    respuesta = cliente.get("/buscar", params={"q": "Tubo de ¾"})

    assert respuesta.status_code == 200
    assert respuesta.json() == {"consulta": "tubo de 3/4", "resultados": [PRODUCTO]}
    assert llamadas == [("Tubo de ¾", 20, None, None)]  # límite por defecto: 20


def test_buscar_con_limite_y_filtros(llamadas: list[Llamada]) -> None:
    params = {"q": "brocha", "limite": 5, "grupo_id": 3, "marca_id": 7}
    cliente.get("/buscar", params=params)

    assert llamadas == [("brocha", 5, 3, 7)]


@pytest.mark.parametrize(
    "params",
    [
        {},  # sin q
        {"q": ""},  # q vacía
        {"q": "x" * 101},  # q demasiado larga
        {"q": "tubo", "limite": 0},
        {"q": "tubo", "limite": 51},
        {"q": "tubo", "grupo_id": 0},
        {"q": "tubo", "marca_id": "abc"},
    ],
)
def test_parametros_invalidos_dan_422(llamadas: list[Llamada], params: dict) -> None:
    respuesta = cliente.get("/buscar", params=params)

    assert respuesta.status_code == 422  # 422 = datos inválidos
    assert llamadas == []  # el servicio ni se llamó
