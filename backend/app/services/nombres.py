"""Nombre limpio para mostrar al cliente.

A diferencia de texto_normalizado (que solo usa la búsqueda), este nombre se ve
en pantalla: conserva tildes y ñ, usa mayúscula inicial y pone la marca al final.
"""

import re

from app.services.normalizacion import (
    PATRON_GUION_EN_MEDIDA,
    expandir_terminos,
    limpiar_basico,
    patron_palabra_completa,
)

# Siglas técnicas que se escriben siempre en mayúsculas.
SIGLAS_TECNICAS = {"pvc", "cpvc", "sap", "led", "thw", "awg", "hdpe", "uv"}

# Palabras frecuentes en nombres de ferretería: sin tilde -> con tilde.
# Una palabra que no esté aquí se muestra tal cual; para mejorar, se agrega.
PALABRAS_CON_TILDE = {
    "acrilica": "acrílica",
    "acrilico": "acrílico",
    "angulo": "ángulo",
    "automatica": "automática",
    "automatico": "automático",
    "boton": "botón",
    "camara": "cámara",
    "carton": "cartón",
    "conexion": "conexión",
    "desague": "desagüe",
    "diametro": "diámetro",
    "economico": "económico",
    "electrica": "eléctrica",
    "electrico": "eléctrico",
    "extension": "extensión",
    "galon": "galón",
    "instantaneo": "instantáneo",
    "jardin": "jardín",
    "lamina": "lámina",
    "lampara": "lámpara",
    "latex": "látex",
    "liquido": "líquido",
    "magnetico": "magnético",
    "maquina": "máquina",
    "marron": "marrón",
    "metalica": "metálica",
    "metalico": "metálico",
    "metrica": "métrica",
    "metrico": "métrico",
    "numero": "número",
    "plastica": "plástica",
    "plastico": "plástico",
    "presion": "presión",
    "proteccion": "protección",
    "rapida": "rápida",
    "rapido": "rápido",
    "reduccion": "reducción",
    "tapon": "tapón",
    "teflon": "teflón",
    "union": "unión",
    "valvula": "válvula",
}

# Comillas de pulgada después de un número: 3/4'' o 3/4” -> 3/4"
PATRON_PULGADA = re.compile(r"(\d)\s*(?:''|\"|”|″)")


def quitar_palabras(texto: str, palabras: list[str]) -> str:
    """Quita cada palabra de la lista (palabra completa, sin importar mayúsculas)."""
    for palabra in palabras:
        clave = limpiar_basico(palabra)
        if clave:
            patron = patron_palabra_completa(clave)
            texto = re.sub(patron, " ", texto, flags=re.IGNORECASE)
    return " ".join(texto.split())


def quitar_proveedor(texto: str, siglas: list[str]) -> str:
    """Quita las siglas de proveedor, también si vienen pegadas a números.

    "MASILLA 1 KG ABC25" -> "MASILLA 1 KG"   (el número pegado también se va)
    "CODO 3/4ABC"        -> "CODO 3/4"       (la medida se conserva)
    "FOCO LEDXYZ"        -> "FOCO LED"
    """
    for sigla in siglas:
        clave = limpiar_basico(sigla)
        if not clave:
            continue
        s = re.escape(clave)
        # 1. Sigla suelta o con números pegados: ABC, ABC25, 1234ABC.
        #    (?<!\d[/.,]) evita comerse el 4 de "3/4ABC" o el 5 de "2.5ABC".
        texto = re.sub(rf"(?<!\w)(?<!\d[/.,])\d*{s}\d*(?!\w)", " ", texto, flags=re.I)
        # 2. Sigla pegada a una medida: se va la sigla y queda la medida.
        texto = re.sub(rf"(?<=\d){s}\d*(?!\w)", " ", texto, flags=re.I)
        # 3. Sigla al final de otra palabra, solo si no tiene vocales: ninguna
        #    palabra en español termina así. Con vocales no, porque una sigla
        #    como "ASS" rompería "GLASS".
        if not re.search("[aeiou]", clave):
            texto = re.sub(rf"(?<=[^\W\d_]){s}\d*(?!\w)", " ", texto, flags=re.I)
    return " ".join(texto.split())


def _formatear_palabra(palabra: str) -> str:
    """Escribe una palabra (ya en minúsculas) como debe verse."""
    if palabra in SIGLAS_TECNICAS:
        return palabra.upper()  # pvc -> PVC
    if any(caracter.isdigit() for caracter in palabra):
        return palabra.upper()  # 40mm -> 40MM, 750w -> 750W
    return PALABRAS_CON_TILDE.get(palabra, palabra)  # galon -> galón


def nombre_para_mostrar(
    articulo: str,
    *,
    codigo: str = "",
    marca: str | None = None,
    abreviaturas: dict[str, str] | None = None,
    palabras_a_quitar: list[str] | None = None,
) -> str:
    """Convierte el nombre del export en el nombre que ve el cliente.

    "UNION   3/4'' MIXTA PAVCO PVC" -> 'Unión 3/4" mixta PVC Pavco'

    codigo: el código del producto; si aparece dentro del nombre, se quita.
    marca: la marca detectada; se quita de donde esté y se pone al final.
    abreviaturas: solo abreviaturas (no sinónimos): el nombre no debe cambiar
        "unión" por "empalme" ni al revés.
    palabras_a_quitar: siglas y nombres de proveedor (vienen del .env).
    """
    # 1. Proveedor y código propio fuera (antes de cambiar mayúsculas).
    texto = quitar_proveedor(articulo, palabras_a_quitar or [])
    texto = quitar_palabras(texto, [codigo])

    # 2. Pulgadas con una sola forma: 3/4'' -> 3/4"  y  1-1/2 -> 1 1/2.
    texto = PATRON_PULGADA.sub(r'\1"', texto)
    texto = PATRON_GUION_EN_MEDIDA.sub(r"\1 \2", texto)

    # 3. Minúsculas (conservando tildes y ñ) y abreviaturas expandidas.
    texto = texto.lower()
    if abreviaturas:
        texto = expandir_terminos(texto, abreviaturas)

    # 4. La marca sale de su lugar; se agrega al final, escrita como en la tabla.
    if marca:
        texto = quitar_palabras(texto, [marca])

    # 5. Cada palabra con su forma correcta y mayúscula solo al inicio.
    palabras = [_formatear_palabra(palabra) for palabra in texto.split()]
    if marca:
        palabras.append(marca)
    nombre = " ".join(palabras)
    return nombre[:1].upper() + nombre[1:]
