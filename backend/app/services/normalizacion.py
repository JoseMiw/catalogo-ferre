"""Normalización de texto para la búsqueda.

El importador la aplica a los nombres de los productos y la API a lo que escribe
el vendedor: así los dos lados quedan en la misma forma y se pueden comparar.
"""

import re
import unicodedata

# Fracciones de un solo carácter (¾) -> texto (3/4).
FRACCIONES_UNICODE = {
    "½": "1/2",
    "¼": "1/4",
    "¾": "3/4",
    "⅛": "1/8",
    "⅜": "3/8",
    "⅝": "5/8",
    "⅞": "7/8",
}

# Decimales de pulgada (lo que va después del punto) -> fracción.
DECIMALES_DE_PULGADA = {
    "5": "1/2",
    "25": "1/4",
    "75": "3/4",
    "125": "1/8",
    "375": "3/8",
    "625": "5/8",
    "875": "7/8",
}

NUMEROS_EN_PALABRAS = {"una": "1", "dos": "2", "tres": "3", "cuatro": "4"}

# Medidas dichas en palabras. El orden importa: "pulgada y media" va antes que
# "media", para que no se convierta solo la palabra "media".
MEDIDAS_EN_PALABRAS: list[tuple[str, str]] = [
    (r"\b(?:una\s+)?pulgada\s+y\s+media\b", "1 1/2"),
    (r"\btres\s+cuartos\b", "3/4"),
    (r"\bun\s+cuarto\b", "1/4"),
    (r"\btres\s+octavos\b", "3/8"),
    (r"\bcinco\s+octavos\b", "5/8"),
    (r"\bmedia\b", "1/2"),
]

# Patrones compilados una sola vez (re.compile) para no repetir el trabajo
# en cada llamada.
PATRON_FRACCION_UNICODE = re.compile(r"(?:(\d)\s*)?([½¼¾⅛⅜⅝⅞])")
PATRON_NUMERO_EN_PALABRAS = re.compile(r"\b(una|dos|tres|cuatro)\s+pulgadas?\b")
PATRON_DECIMAL_CON_COMILLAS = re.compile(r"(?<![\d.,])0?[.,](\d{1,3})\s*(?:''|\"|”|″)")
PATRON_COMILLAS_DE_PULGADA = re.compile(r"(\d)\s*(?:''|\"|”|″)")
PATRON_PALABRA_PULGADA = re.compile(r"(\d)\s*(?:de\s+)?(?:pulgadas?|pulg)\b\.?")
PATRON_GUION_EN_MEDIDA = re.compile(r"(\d)\s*-\s*(\d+/\d+)")


def quitar_tildes(texto: str) -> str:
    """Quita tildes y diéresis: "Unión" -> "Union", "cañería" -> "caneria".

    NFD separa cada letra de su tilde ("ó" pasa a ser "o" + "´"); luego se
    descartan las tildes sueltas, que Unicode llama caracteres "combining".
    """
    descompuesto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in descompuesto if not unicodedata.combining(c))


def _reemplazar_fraccion_unicode(coincidencia: re.Match[str]) -> str:
    entero, fraccion = coincidencia.groups()
    texto = FRACCIONES_UNICODE[fraccion]
    return f"{entero} {texto}" if entero else texto  # "1½" -> "1 1/2"


def _reemplazar_decimal(coincidencia: re.Match[str]) -> str:
    # Si el decimal no es una medida conocida (0.3"), se deja como estaba.
    return DECIMALES_DE_PULGADA.get(coincidencia.group(1), coincidencia.group(0))


def normalizar_medidas(texto: str) -> str:
    """Unifica las medidas en pulgadas a una sola forma: 3/4, 1 1/2, 1...

    Espera el texto en minúsculas y sin tildes (lo hace normalizar_texto).
    Ejemplos: 3/4'' -> 3/4,  ¾ -> 3/4,  0.75" -> 3/4,  tres cuartos -> 3/4.
    """
    # 1. Fracciones de un carácter: ¾ -> 3/4. "⁄" es la barra especial de fracción.
    texto = PATRON_FRACCION_UNICODE.sub(_reemplazar_fraccion_unicode, texto)
    texto = texto.replace("⁄", "/")

    # 2. Medidas en palabras: "tres cuartos" -> 3/4, "dos pulgadas" -> 2.
    for patron, reemplazo in MEDIDAS_EN_PALABRAS:
        texto = re.sub(patron, reemplazo, texto)
    texto = PATRON_NUMERO_EN_PALABRAS.sub(
        lambda c: NUMEROS_EN_PALABRAS[c.group(1)], texto
    )

    # 3. Decimales con comillas: 0.75" -> 3/4 (sin comillas no, puede ser 0.75 L).
    texto = PATRON_DECIMAL_CON_COMILLAS.sub(_reemplazar_decimal, texto)

    # 4. Comillas de pulgada después de un número: 3/4" o 3/4'' -> 3/4.
    texto = PATRON_COMILLAS_DE_PULGADA.sub(r"\1", texto)

    # 5. La palabra pulgada después de un número: "3/4 de pulgada" -> 3/4.
    texto = PATRON_PALABRA_PULGADA.sub(r"\1", texto)

    # 6. Guion entre entero y fracción: 1-1/2 -> 1 1/2.
    return PATRON_GUION_EN_MEDIDA.sub(r"\1 \2", texto)


def limpiar_basico(texto: str) -> str:
    """Minúsculas, sin tildes y espacios simples."""
    # split() corta por cualquier cantidad de espacios; join() los une con uno solo.
    return " ".join(quitar_tildes(texto.lower()).split())


def patron_palabra_completa(termino: str) -> str:
    """Patrón que encuentra el término solo como palabra completa.

    (?<!\\w) = "antes no hay letra ni número", (?!\\w) = "después tampoco".
    Si el término empieza o termina en un símbolo (como "p/"), ese lado no se
    exige, para que "p/pvc" también se encuentre.
    """
    patron = re.escape(termino)  # escape: "/" o "." se toman literal, no como regex
    if termino[0].isalnum():
        patron = r"(?<!\w)" + patron
    if termino[-1].isalnum():
        patron += r"(?!\w)"
    return patron


def expandir_terminos(texto: str, diccionario: dict[str, str]) -> str:
    """Cambia abreviaturas y sinónimos por su término canónico.

    diccionario: {"torn": "tornillo", "empalme": "union", ...}, normalmente
    cargado de la tabla sinonimo. Se reemplaza todo en una sola pasada, así que
    los reemplazos no se encadenan.
    """
    if not diccionario:
        return texto
    # Claves y valores en la misma forma que el texto (minúsculas, sin tildes).
    limpio = {limpiar_basico(t): limpiar_basico(c) for t, c in diccionario.items()}
    # Los términos más largos primero: "llave de paso" se prueba antes que "llave".
    terminos = sorted(limpio, key=len, reverse=True)
    patron = "|".join(patron_palabra_completa(termino) for termino in terminos)
    # Se agregan espacios alrededor ("p/pvc" -> " para pvc") y luego se limpian.
    texto = re.sub(patron, lambda c: f" {limpio[c.group(0)]} ", texto)
    return " ".join(texto.split())


def normalizar_texto(texto: str, diccionario: dict[str, str] | None = None) -> str:
    """Deja un texto listo para buscar: minúsculas, sin tildes, medidas
    unificadas, espacios simples y, si se pasa un diccionario, abreviaturas y
    sinónimos expandidos.

    "UNION   3/4'' MIXTA PAVCO" -> "union 3/4 mixta pavco"
    "PEGAM P/ PVC 1/4 GL"      -> "pegamento para pvc 1/4 galon" (con diccionario)
    """
    texto = quitar_tildes(texto.lower())
    texto = normalizar_medidas(texto)
    texto = " ".join(texto.split())
    if diccionario:
        texto = expandir_terminos(texto, diccionario)
    return texto
