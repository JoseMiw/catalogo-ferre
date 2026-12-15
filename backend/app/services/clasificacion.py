"""Clasificación de productos: marca y grupo a partir del nombre y la categoría."""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from app.services.normalizacion import (
    limpiar_basico,
    normalizar_texto,
    patron_palabra_completa,
)

GRUPO_POR_DEFECTO = "Otros"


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


@dataclass
class ReglaGrupo:
    """Qué categorías y qué palabras del nombre llevan a un grupo."""

    nombre: str
    categorias: set[str]  # en minúsculas y sin tildes
    palabras: list[str]  # en minúsculas y sin tildes
    # Todas las palabras en una sola búsqueda. init=False: no se pasa al crear la
    # regla, se calcula en __post_init__.
    patron: re.Pattern[str] | None = field(init=False, default=None)

    def __post_init__(self) -> None:
        """Se ejecuta sola justo después de crear la regla.

        Preparar ("compilar") un patrón es lento: se hace una vez por grupo y no
        una vez por palabra en cada producto.
        """
        if self.palabras:
            # Las más largas primero: "llave de paso" se prueba antes que "llave".
            palabras = sorted(self.palabras, key=len, reverse=True)
            # "|" significa "o": tubo|codo|union
            self.patron = re.compile("|".join(map(patron_palabra_completa, palabras)))


def cargar_reglas_grupos(ruta: Path) -> list[ReglaGrupo]:
    """Lee un JSON {"Grupo": {"categorias": [...], "palabras": [...]}, ...}.

    La demo usa scripts/demo/grupos.json; el negocio real, uno propio en data/.
    """
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    return [
        ReglaGrupo(
            nombre=nombre,
            categorias={limpiar_basico(c) for c in regla.get("categorias", [])},
            palabras=[limpiar_basico(p) for p in regla.get("palabras", [])],
        )
        for nombre, regla in datos.items()
    ]


def asignar_grupo(
    categoria: str | None,
    articulo: str,
    reglas: list[ReglaGrupo],
    diccionario: dict[str, str] | None = None,
) -> str:
    """Devuelve el nombre del grupo del producto.

    1. Si la categoría está en alguna regla, ese grupo.
    2. Si no, la palabra clave que aparece más a la izquierda del nombre
       (la primera palabra suele ser el tipo de producto).
    3. Si nada encaja, "Otros".

    diccionario: abreviaturas, para que "TORN" se reconozca como "tornillo".
    """
    if categoria:
        clave = limpiar_basico(categoria)
        for regla in reglas:
            if clave in regla.categorias:
                return regla.nombre

    texto = normalizar_texto(articulo, diccionario)
    grupo_elegido = GRUPO_POR_DEFECTO
    # (posición, -largo): gana la menor posición y, si empatan, la palabra más
    # larga ("llave de paso" antes que "llave"), por eso el largo va en negativo.
    mejor_ubicacion = (len(texto) + 1, 0)

    for regla in reglas:
        # search devuelve la coincidencia que está más a la izquierda.
        coincidencia = regla.patron.search(texto) if regla.patron else None
        if coincidencia:
            ubicacion = (coincidencia.start(), -len(coincidencia.group()))
            if ubicacion < mejor_ubicacion:
                mejor_ubicacion = ubicacion
                grupo_elegido = regla.nombre

    return grupo_elegido
