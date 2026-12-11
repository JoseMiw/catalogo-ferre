"""Convierte textos en embeddings: listas de 384 números que representan su
significado. Textos con significado parecido dan números parecidos.

Usa el modelo directamente con onnxruntime + sentencepiece (antes: fastembed),
en su versión cuantizada a 8 bits. Así cabe en los 512 MB del plan gratis de
Render (con el de 32 bits, solo cargarlo llegaba a ~490 MB).

Los archivos del modelo se descargan con scripts/descargar_modelo.py.
"""

import os
from functools import cache
from pathlib import Path

import numpy as np
import onnxruntime as ort
import sentencepiece as spm

# Debe ser el mismo para los productos y para las consultas: si cambia, hay que
# recalcular todos los embeddings.
MODELO = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DIMENSIONES = 384

CARPETA_MODELO = Path(
    os.environ.get("MODELO_DIR", Path(__file__).resolve().parents[3] / "modelo")
)
ARCHIVO_ONNX = "model_quantized.onnx"
ARCHIVO_TOKENIZADOR = "sentencepiece.bpe.model"

# El modelo lee como máximo 128 piezas, contando las 2 marcas de inicio y fin.
MAX_PIEZAS = 128

# Números especiales del modelo (vienen de XLM-RoBERTa, en el que se basa).
INICIO, RELLENO, FIN, DESCONOCIDA = 0, 1, 2, 3

TAMANO_LOTE = 32  # cuántos textos se procesan juntos al vectorizar muchos


def texto_para_embedding(nombre: str, grupo: str) -> str:
    """Lo que lee el modelo: el nombre y el grupo, que le da contexto.

    "Guantes de nitrilo talla M", "Seguridad y limpieza"
    -> "Guantes de nitrilo talla M. Seguridad y limpieza"
    """
    return f"{nombre}. {grupo}"


def vector_a_texto(vector: list[float]) -> str:
    """[0.12, -0.03] -> "[0.12,-0.03]", el formato que entiende pgvector."""
    return "[" + ",".join(str(numero) for numero in vector) + "]"


def piezas_a_ids(piezas: list[int]) -> list[int]:
    """Pasa las piezas de sentencepiece a los números que espera el modelo.

    El modelo numera distinto que sentencepiece: corre todo 1 lugar (la pieza 5
    es la 6), la pieza desconocida (0) es la 3, y agrega inicio (0) y fin (2).
    Si el texto es muy largo, se recorta.

    [5, 0, 9] -> [0, 6, 3, 10, 2]
    """
    recortadas = piezas[: MAX_PIEZAS - 2]
    return [INICIO, *(DESCONOCIDA if p == 0 else p + 1 for p in recortadas), FIN]


def rellenar(listas: list[list[int]]) -> tuple[np.ndarray, np.ndarray]:
    """Iguala el largo de varias listas de ids para procesarlas juntas.

    Devuelve los ids rellenados y la "máscara": 1 donde hay una pieza real y 0
    donde hay relleno, para que el relleno no cuente.
    """
    largo = max(len(ids) for ids in listas)
    ids = np.full((len(listas), largo), RELLENO, dtype=np.int64)
    mascara = np.zeros((len(listas), largo), dtype=np.int64)
    for fila, lista in enumerate(listas):
        ids[fila, : len(lista)] = lista
        mascara[fila, : len(lista)] = 1
    return ids, mascara


def promediar(salida: np.ndarray, mascara: np.ndarray) -> np.ndarray:
    """Mean pooling: el modelo da un vector por pieza; el del texto es el
    promedio de los vectores de sus piezas reales (sin contar el relleno).

    salida: (textos, piezas, 384) · mascara: (textos, piezas) -> (textos, 384)
    """
    peso = mascara[..., np.newaxis].astype(salida.dtype)
    return (salida * peso).sum(axis=1) / peso.sum(axis=1)


@cache
def _tokenizador() -> spm.SentencePieceProcessor:
    return spm.SentencePieceProcessor(model_file=_ruta(ARCHIVO_TOKENIZADOR))


# @cache guarda el resultado de la primera llamada: el modelo se carga una sola
# vez (tarda unos segundos) y las siguientes llamadas reusan el mismo.
@cache
def _sesion() -> ort.InferenceSession:
    return ort.InferenceSession(_ruta(ARCHIVO_ONNX), providers=["CPUExecutionProvider"])


def _ruta(nombre: str) -> str:
    ruta = CARPETA_MODELO / nombre
    if not ruta.exists():
        raise RuntimeError(
            f"Falta el modelo ({ruta}). Corre: py scripts/descargar_modelo.py"
        )
    return str(ruta)


def precargar_modelo() -> None:
    """Carga el modelo ya, para que la primera búsqueda no tarde de más."""
    _tokenizador()
    _sesion()


def vectorizar(textos: list[str]) -> list[list[float]]:
    """Un embedding por cada texto, en el mismo orden."""
    tokenizador, sesion = _tokenizador(), _sesion()
    entradas = {entrada.name for entrada in sesion.get_inputs()}
    vectores: list[list[float]] = []
    for inicio in range(0, len(textos), TAMANO_LOTE):
        lote = textos[inicio : inicio + TAMANO_LOTE]
        ids, mascara = rellenar([piezas_a_ids(tokenizador.encode(t)) for t in lote])
        datos = {"input_ids": ids, "attention_mask": mascara}
        if "token_type_ids" in entradas:
            datos["token_type_ids"] = np.zeros_like(ids)
        salida = sesion.run(None, datos)[0]
        # tolist() pasa los arrays de numpy a listas normales de Python.
        vectores.extend(promediar(salida, mascara).tolist())
    return vectores
