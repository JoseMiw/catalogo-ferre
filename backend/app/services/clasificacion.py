"""Clasificación de productos: marca (y luego grupo) a partir del nombre."""

import re

from app.services.normalizacion import (
    limpiar_basico,
    normalizar_texto,
    patron_palabra_completa,
)


def detectar_marca(articulo: str, marcas: list[str]) -> str | None:
    """Busca en el nombre una marca de la lista y la devuelve tal como está escrita
    en la lista ("Truper"), o None si no encuentra ninguna.

    marcas: normalmente cargada de la tabla marca. Si hay varias marcas en el
    nombre, gana la que aparece más a la derecha (la marca suele ir al final).
    """
    texto = normalizar_texto(articulo)
    marca_elegida: str | None = None
    # (posición, largo): una tupla se compara primero por posición y, si empata,
    # por largo; así gana la más a la derecha y, a igual posición, la más larga.
    mejor_ubicacion = (-1, 0)

    for marca in marcas:
        clave = limpiar_basico(marca)
        if not clave:
            continue
        # finditer devuelve todas las apariciones, no solo la primera.
        for coincidencia in re.finditer(patron_palabra_completa(clave), texto):
            ubicacion = (coincidencia.start(), len(clave))
            if ubicacion > mejor_ubicacion:
                mejor_ubicacion = ubicacion
                marca_elegida = marca

    return marca_elegida
