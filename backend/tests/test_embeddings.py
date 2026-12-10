# Estos tests no cargan el modelo: solo prueban las funciones que arman textos.
from app.services.embeddings import texto_para_embedding, vector_a_texto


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
