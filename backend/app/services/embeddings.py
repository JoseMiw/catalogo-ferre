"""Convierte textos en embeddings: listas de 384 números que representan su
significado. Textos con significado parecido dan números parecidos."""

from functools import cache

from fastembed import TextEmbedding

# Modelo multilingüe (entiende español), 384 dimensiones, ~220 MB.
# Debe ser el mismo para los productos y para las consultas: si cambia, hay que
# recalcular todos los embeddings.
MODELO = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DIMENSIONES = 384


def texto_para_embedding(nombre: str, grupo: str) -> str:
    """Lo que lee el modelo: el nombre y el grupo, que le da contexto.

    "Guantes de nitrilo talla M", "Seguridad y limpieza"
    -> "Guantes de nitrilo talla M. Seguridad y limpieza"
    """
    return f"{nombre}. {grupo}"


def vector_a_texto(vector: list[float]) -> str:
    """[0.12, -0.03] -> "[0.12,-0.03]", el formato que entiende pgvector."""
    return "[" + ",".join(str(numero) for numero in vector) + "]"


# @cache guarda el resultado de la primera llamada: el modelo se carga una sola
# vez (tarda unos segundos) y las siguientes llamadas reusan el mismo.
@cache
def _modelo() -> TextEmbedding:
    return TextEmbedding(model_name=MODELO)


def precargar_modelo() -> None:
    """Carga el modelo ya, para que la primera búsqueda no tarde de más."""
    _modelo()


def vectorizar(textos: list[str]) -> list[list[float]]:
    """Un embedding por cada texto, en el mismo orden."""
    # embed() devuelve arrays de numpy; tolist() los pasa a listas normales.
    return [vector.tolist() for vector in _modelo().embed(textos)]
