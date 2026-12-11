"""Descarga los 2 archivos del modelo de IA a la carpeta modelo/ (~125 MB).

Se corre una vez en tu PC y en Render durante el build. Las versiones están
fijadas (commit + huella sha256): siempre es exactamente el mismo modelo, y si
un archivo llega corrupto o distinto, el script falla en vez de usarlo.

Uso:
    py scripts/descargar_modelo.py
"""

import hashlib
import os
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CARPETA = Path(os.environ.get("MODELO_DIR", RAIZ / "modelo"))

# (repositorio en Hugging Face, commit, ruta en el repositorio, tamaño en
# bytes, sha256). Se guarda en modelo/ solo con el nombre del archivo.
ARCHIVOS = [
    (
        # El modelo en formato ONNX, cuantizado a 8 bits: sus números se guardan
        # con menos precisión. Ocupa la mitad y al cargarse llega a ~280 MB de
        # memoria en vez de ~490 MB: sin esto no cabe en los 512 MB de Render.
        # Sus vectores se parecen 99.8% a los del modelo de 32 bits.
        "Xenova/paraphrase-multilingual-MiniLM-L12-v2",
        "2c4055b12046f11709e9df2c122e59ffbdc2f900",
        "onnx/model_quantized.onnx",
        118_308_126,
        "66fc00f5f29afcaff34092e1bdd20008ca3918265a82fb9695a551e510cc4ebc",
    ),
    (
        # El tokenizador original del modelo (sentencepiece).
        "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        "e8f8c211226b894fcb81acc59f3b34ba3efd5f42",
        "sentencepiece.bpe.model",
        5_069_051,
        "cfc8146abe2a0488e9e2a0c56de7952f7c11ab059eca145a0a727afce0db2865",
    ),
]


def huella(ruta: Path) -> str:
    """sha256 del archivo, leído por partes para no cargarlo entero en memoria."""
    calculo = hashlib.sha256()
    with ruta.open("rb") as archivo:
        while parte := archivo.read(1024 * 1024):  # de 1 MB en 1 MB
            calculo.update(parte)
    return calculo.hexdigest()


def main() -> None:
    CARPETA.mkdir(parents=True, exist_ok=True)
    for repositorio, commit, ruta, tamano, sha256 in ARCHIVOS:
        nombre = Path(
            ruta
        ).name  # "onnx/model_quantized.onnx" -> "model_quantized.onnx"
        destino = CARPETA / nombre
        # Si ya está, basta comparar el tamaño (instantáneo): la huella ya se
        # revisó al descargarlo. Importa en Render, que corre esto al arrancar
        # con solo 0.1 de CPU.
        if destino.exists() and destino.stat().st_size == tamano:
            print(f"{nombre}: ya está descargado.")
            continue

        url = f"https://huggingface.co/{repositorio}/resolve/{commit}/{ruta}"
        print(f"{nombre}: descargando...")
        temporal = destino.with_suffix(".parcial")
        urllib.request.urlretrieve(url, temporal)
        if huella(temporal) != sha256:
            temporal.unlink()
            sys.exit(f"{nombre}: la huella no coincide; no se usa el archivo.")
        temporal.replace(destino)  # recién al final: nunca queda uno a medias
        print(f"{nombre}: listo.")


if __name__ == "__main__":
    main()
