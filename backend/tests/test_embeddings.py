# Estos tests no cargan el modelo: solo prueban las funciones que arman textos.
import numpy as np

from app.services.embeddings import (
    MAX_PIEZAS,
    piezas_a_ids,
    promediar,
    rellenar,
    texto_para_embedding,
    vector_a_texto,
)


def test_texto_junta_nombre_y_grupo() -> None:
    texto = texto_para_embedding("Guantes de nitrilo talla M", "Seguridad y limpieza")
    assert texto == "Guantes de nitrilo talla M. Seguridad y limpieza"


def test_texto_con_medidas_y_marca() -> None:
    texto = texto_para_embedding("Tubo SAP 3/4 x 5m Pavco", "Tubería y gasfitería")
    assert texto == "Tubo SAP 3/4 x 5m Pavco. Tubería y gasfitería"


def test_vector_a_texto_formato_pgvector() -> None:
    assert vector_a_texto([0.12, -0.03, 1.0]) == "[0.12,-0.03,1.0]"


def test_vector_a_texto_sin_espacios() -> None:
    assert " " not in vector_a_texto([0.5, 0.25])


# --- Piezas, relleno y promedio (sin el modelo) -------------------------------


def test_piezas_a_ids_corre_un_lugar_y_agrega_inicio_y_fin() -> None:
    assert piezas_a_ids([5, 9]) == [0, 6, 10, 2]


def test_piezas_a_ids_pieza_desconocida() -> None:
    # sentencepiece usa 0 para lo desconocido; el modelo usa 3.
    assert piezas_a_ids([5, 0, 9]) == [0, 6, 3, 10, 2]


def test_piezas_a_ids_texto_vacio() -> None:
    assert piezas_a_ids([]) == [0, 2]


def test_piezas_a_ids_recorta_textos_largos() -> None:
    ids = piezas_a_ids(list(range(10, 500)))
    assert len(ids) == MAX_PIEZAS
    assert ids[0] == 0 and ids[-1] == 2  # inicio y fin se conservan


def test_rellenar_iguala_largos_y_marca_el_relleno() -> None:
    ids, mascara = rellenar([[0, 6, 2], [0, 2]])
    assert ids.tolist() == [[0, 6, 2], [0, 2, 1]]  # 1 = relleno
    assert mascara.tolist() == [[1, 1, 1], [1, 1, 0]]


def test_promediar_ignora_el_relleno() -> None:
    # 1 texto, 3 piezas (la última es relleno), vectores de 2 números.
    salida = np.array([[[1.0, 2.0], [3.0, 4.0], [100.0, 100.0]]])
    mascara = np.array([[1, 1, 0]])
    assert promediar(salida, mascara).tolist() == [[2.0, 3.0]]
