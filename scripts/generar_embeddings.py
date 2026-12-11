"""Calcula los embeddings de los productos que no lo tienen (embedding NULL).

Se corre en local, nunca en Render. Antes, una sola vez, descarga el modelo:
    py scripts/descargar_modelo.py

Uso:
    py scripts/generar_embeddings.py
    py scripts/generar_embeddings.py --todos    (recalcula todos)
"""

import argparse
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "backend"))

from app.db import conectar  # noqa: E402 (import después de modificar sys.path)
from app.services.embeddings import (  # noqa: E402
    texto_para_embedding,
    vector_a_texto,
    vectorizar,
)

SQL_PENDIENTES = """
select p.id, p.nombre_mostrar, g.nombre
from producto p
join grupo g on g.id = p.grupo_id
where %(todos)s or p.embedding is null
order by p.id
"""

SQL_GUARDAR = """
update producto
set embedding = %(embedding)s::extensions.vector
where id = %(id)s
"""


def leer_argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Calcula embeddings de productos.")
    parser.add_argument(
        "--todos",
        action="store_true",  # si se escribe --todos vale True; si no, False
        help="recalcula todos, no solo los que no tienen embedding",
    )
    return parser.parse_args()


def main() -> None:
    argumentos = leer_argumentos()
    load_dotenv(RAIZ / ".env")

    try:
        with conectar() as conexion:
            filas = conexion.execute(
                SQL_PENDIENTES, {"todos": argumentos.todos}
            ).fetchall()
            if not filas:
                print("Todos los productos ya tienen embedding.")
                return

            print(f"Calculando {len(filas)} embeddings...")
            textos = [texto_para_embedding(nombre, grupo) for _, nombre, grupo in filas]
            vectores = vectorizar(textos)

            # Todo se guarda en una sola transacción: o se guardan todos o ninguno.
            with conexion.cursor() as cursor:
                cursor.executemany(
                    SQL_GUARDAR,
                    [
                        {"id": id_producto, "embedding": vector_a_texto(vector)}
                        for (id_producto, _, _), vector in zip(
                            filas, vectores, strict=True
                        )
                    ],
                )
    except (RuntimeError, psycopg.OperationalError) as error:
        sys.exit(f"No se pudo calcular: {error}")

    print(f"Guardados: {len(filas)} embeddings.")


if __name__ == "__main__":
    main()
