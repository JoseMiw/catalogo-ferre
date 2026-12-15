"""Cruce de dos listas de productos que no comparten código, por el nombre.

A cada producto de Taqini se le busca su pareja en la lista de SAYGE. Ante la
duda no se decide: el caso queda como "dudoso" para que lo revise una persona.
"""

import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import StrEnum

from rapidfuzz import fuzz, process

from app.services.lectura import ErrorFila, celda_a_texto
from app.services.nombres import quitar_proveedor
from app.services.normalizacion import normalizar_texto

# Parecido mínimo (0 a 100) para cada decisión.
PARECIDO_MINIMO = 75  # por debajo, ni siquiera se propone
PARECIDO_SEGURO = 90
PARECIDO_CON_FABRICA = 80  # basta menos si coincide el código de fábrica
PARECIDO_CON_CODIGO = 60  # basta menos si el código Taqini ya es el de SAYGE
PARECIDO_ENTRE_PALABRAS = 85  # "cerradura" y "ceradura" son la misma palabra
MAXIMO_CANDIDATOS = 3  # opciones que se muestran por cada producto dudoso

# Los códigos SAYGE tienen 5 o 7 cifras.
LARGO_CORTO = 5
LARGOS_VALIDOS = {5, 7}

# "6x1" -> "6 x 1" y "1kg" -> "1 kg": así se comparan igual pegados o separados.
PATRON_POR = re.compile(r"(?<=\d)x(?=\d)")
PATRON_UNIDAD_PEGADA = re.compile(r"(?<![a-z\d])(\d+(?:[./]\d+)*)(?=[a-z])")
# Un número suelto: 5, 2.5, 3/4 o 1 1/2 (que cuenta como una sola medida).
PATRON_NUMERO = re.compile(r"(?<![\w./])(?:\d+ \d+/\d+|\d+(?:[./]\d+)*)(?!\w)")
PATRON_CODIGO_FABRICA = re.compile(r"\d{5,}")
# Códigos Taqini que son el de SAYGE, con o sin un 0 adelante: 013169 o 13169.
PATRON_CODIGO_COMPARTIDO = re.compile(r"0?(\d{5})")


class Estado(StrEnum):
    """Resultado del cruce. StrEnum: un texto que solo puede tener estos valores."""

    SEGURO = "seguro"
    DUDOSO = "dudoso"
    SIN_PAREJA = "sin pareja"


@dataclass
class ProductoSayge:
    codigo: str
    nombre: str
    aviso: str | None = None  # si el código tiene algo raro


@dataclass
class Candidato:
    sayge: ProductoSayge
    parecido: int
    motivo: str | None  # por qué es dudoso; None = es seguro


@dataclass
class Cruce:
    codigo_taqini: str
    nombre: str
    estado: Estado
    candidatos: list[Candidato] = field(default_factory=list)


@dataclass
class NombreComparable:
    """Un nombre ya limpio y separado en las partes que se comparan."""

    texto: str
    numeros: Counter[str]  # Counter: cuántas veces aparece cada número
    codigos_fabrica: set[str]
    palabras: list[str]


# --- Leer la lista de SAYGE --------------------------------------------------


def completar_codigo(codigo: str) -> tuple[str, str | None]:
    """Devuelve los ceros que Excel borró: "1234" -> "01234".

    El segundo valor es un aviso si el largo no es el esperado.
    """
    if not codigo.isdecimal():
        return codigo, "el código SAYGE no es un número"
    codigo = codigo.zfill(LARGO_CORTO)
    if len(codigo) not in LARGOS_VALIDOS:
        return codigo, f"el código SAYGE tiene {len(codigo)} cifras"
    return codigo, None


def codigo_compartido(codigo_taqini: str) -> str | None:
    """El código SAYGE que lleva dentro el de Taqini: "013169" -> "13169".

    None si es de otro tipo (M4752 o un código de barras).
    """
    coincidencia = PATRON_CODIGO_COMPARTIDO.fullmatch(codigo_taqini)
    return coincidencia.group(1) if coincidencia else None


def leer_sayge(
    filas: Sequence[Sequence[object]],
) -> tuple[list[ProductoSayge], list[ErrorFila]]:
    """Lista sin encabezados: columna A = código, columna B = nombre."""
    productos: list[ProductoSayge] = []
    errores: list[ErrorFila] = []
    vistos: set[tuple[str, str]] = set()
    for numero, fila in enumerate(filas, start=1):
        codigo, nombre = [*map(celda_a_texto, fila[:2]), "", ""][:2]
        if not codigo and not nombre:
            continue
        if not codigo or not nombre:
            falta = "el nombre" if codigo else "el código"
            errores.append(ErrorFila(numero, f"falta {falta}"))
            continue
        codigo, aviso = completar_codigo(codigo)
        clave = (codigo, normalizar_texto(nombre))
        if clave not in vistos:  # filas repetidas: se quedan una sola vez
            vistos.add(clave)
            productos.append(ProductoSayge(codigo, nombre, aviso))
    return productos, errores


# --- Comparar dos nombres ----------------------------------------------------


def preparar_nombre(nombre: str, siglas: list[str]) -> NombreComparable:
    texto = normalizar_texto(quitar_proveedor(nombre, siglas))
    texto = PATRON_POR.sub(" x ", texto)
    texto = PATRON_UNIDAD_PEGADA.sub(r"\1 ", texto)
    numeros = PATRON_NUMERO.findall(texto)
    palabras = re.findall(r"[a-z0-9&]+", PATRON_NUMERO.sub(" ", texto))
    return NombreComparable(
        texto=" ".join([*numeros, *palabras]),
        numeros=Counter(numeros),
        codigos_fabrica={n for n in numeros if PATRON_CODIGO_FABRICA.fullmatch(n)},
        palabras=palabras,
    )


def _misma_palabra(a: str, b: str) -> bool:
    """Iguales, con un error de tipeo, o una es abreviatura de la otra."""
    if a == b:
        return True
    if any(c.isdigit() for c in a + b):
        return False  # "m6" y "m8" se parecen, pero son medidas distintas
    corta, larga = sorted((a, b), key=len)
    if len(corta) >= 4 and larga.startswith(corta):
        return True
    return fuzz.ratio(a, b) >= PARECIDO_ENTRE_PALABRAS


def palabras_sin_pareja(a: list[str], b: list[str]) -> list[str]:
    """Las palabras de cada nombre que no están en el otro."""
    libres = list(b)
    sobran: list[str] = []
    for palabra in a:
        pareja = next((otra for otra in libres if _misma_palabra(palabra, otra)), None)
        if pareja is None:
            sobran.append(palabra)
        else:
            libres.remove(pareja)
    return sobran + libres


def comparar(a: NombreComparable, b: NombreComparable) -> tuple[int, str | None] | None:
    """(parecido, motivo de duda), o None si son productos distintos."""
    parecido = round(fuzz.token_sort_ratio(a.texto, b.texto))
    misma_fabrica = bool(a.codigos_fabrica & b.codigos_fabrica)

    if a.numeros != b.numeros:
        if misma_fabrica:
            return parecido, "mismo código de fábrica, pero otra medida"
        # "<=" entre Counter: todos los números de uno están en el otro.
        falta_un_numero = a.numeros <= b.numeros or b.numeros <= a.numeros
        if falta_un_numero and parecido >= PARECIDO_MINIMO:
            return parecido, "a uno de los nombres le falta un número"
        return None  # 1/2 contra 3/4: no son el mismo

    if misma_fabrica and parecido >= PARECIDO_CON_FABRICA:
        return parecido, None
    if parecido < PARECIDO_MINIMO and not misma_fabrica:
        return None
    sobran = palabras_sin_pareja(a.palabras, b.palabras)
    if sobran:
        return parecido, f"no coincide: {', '.join(sobran)}"
    if parecido < PARECIDO_SEGURO:
        return parecido, "el nombre es distinto"
    return parecido, None


def comparar_mismo_codigo(
    a: NombreComparable, b: NombreComparable
) -> tuple[int, str | None]:
    """Como comparar, pero el código ya coincide: el nombre solo lo confirma."""
    parecido = round(fuzz.token_sort_ratio(a.texto, b.texto))
    if parecido < PARECIDO_CON_CODIGO:
        return parecido, "mismo código, pero el nombre es muy distinto"
    if not (a.numeros <= b.numeros or b.numeros <= a.numeros):
        return parecido, "mismo código, pero otra medida"
    return parecido, None


# --- Cruzar las dos listas ---------------------------------------------------


def _decidir(codigo: str, nombre: str, candidatos: list[Candidato]) -> Cruce:
    """Elige entre los candidatos de un producto (o los deja como dudosos)."""
    if not candidatos:
        return Cruce(codigo, nombre, Estado.SIN_PAREJA)
    compartido = codigo_compartido(codigo)
    # Primero el del mismo código, luego los seguros y luego los más parecidos.
    candidatos.sort(
        key=lambda c: (
            c.sayge.codigo != compartido,
            c.motivo is not None,
            -c.parecido,
        )
    )
    seguros = [c for c in candidatos if c.motivo is None]
    primero = candidatos[0]

    if primero.sayge.codigo == compartido:
        # Otro código con un nombre que calza mejor: las dos pistas se contradicen.
        contradicen = [
            c
            for c in seguros
            if c.sayge.codigo != compartido
            and (primero.motivo or c.parecido > primero.parecido)
        ]
        if primero.motivo is None and not contradicen:
            return Cruce(codigo, nombre, Estado.SEGURO, [primero])
        for candidato in contradicen:
            candidato.motivo = "el nombre calza, pero el código Taqini apunta a otro"
        if contradicen and primero.motivo is None:
            primero.motivo = "mismo código, pero hay otro nombre más parecido"
        dudosos = [primero, *contradicen] if contradicen else candidatos
        return Cruce(codigo, nombre, Estado.DUDOSO, dudosos[:MAXIMO_CANDIDATOS])

    identicos = [c for c in seguros if c.parecido == 100]
    elegibles = identicos or seguros
    if len({c.sayge.codigo for c in elegibles}) == 1:
        return Cruce(codigo, nombre, Estado.SEGURO, elegibles[:1])
    for candidato in elegibles:
        candidato.motivo = "hay varios códigos SAYGE posibles"
    return Cruce(codigo, nombre, Estado.DUDOSO, candidatos[:MAXIMO_CANDIDATOS])


def cruzar(
    taqini: list[tuple[str, str]], sayge: list[ProductoSayge], siglas: list[str]
) -> list[Cruce]:
    """Busca la pareja de cada (código, nombre) de Taqini en la lista SAYGE."""
    preparados = [preparar_nombre(p.nombre, siglas) for p in sayge]
    textos = [p.texto for p in preparados]
    por_fabrica: dict[str, set[int]] = {}  # código de fábrica -> posiciones
    for posicion, preparado in enumerate(preparados):
        for fabrica in preparado.codigos_fabrica:
            por_fabrica.setdefault(fabrica, set()).add(posicion)

    por_codigo: dict[str, set[int]] = {}  # código SAYGE -> posiciones
    for posicion, producto in enumerate(sayge):
        por_codigo.setdefault(producto.codigo, set()).add(posicion)

    cruces: list[Cruce] = []
    for codigo, nombre in taqini:
        buscado = preparar_nombre(nombre, siglas)
        # extract compara con toda la lista y devuelve (texto, parecido, posición).
        parecidos = process.extract(
            buscado.texto,
            textos,
            scorer=fuzz.token_sort_ratio,
            score_cutoff=PARECIDO_MINIMO,
            limit=None,
        )
        posiciones = {posicion for _, _, posicion in parecidos}
        for fabrica in buscado.codigos_fabrica:
            posiciones |= por_fabrica.get(fabrica, set())

        mismo_codigo = por_codigo.get(codigo_compartido(codigo) or "", set())
        posiciones |= mismo_codigo

        candidatos: list[Candidato] = []
        for posicion in sorted(posiciones):
            if posicion in mismo_codigo:
                resultado = comparar_mismo_codigo(buscado, preparados[posicion])
            else:
                resultado = comparar(buscado, preparados[posicion])
            if resultado:
                parecido, motivo = resultado
                producto = sayge[posicion]
                candidatos.append(
                    Candidato(producto, parecido, motivo or producto.aviso)
                )
        cruces.append(_decidir(codigo, nombre, candidatos))

    # Un código SAYGE no puede quedar en dos productos: /admin lo rechazaría.
    # Si uno de ellos ya lleva ese código en Taqini, se lo queda.
    usos = Counter(
        c.candidatos[0].sayge.codigo for c in cruces if c.estado is Estado.SEGURO
    )
    for cruce in cruces:
        if cruce.estado is Estado.SEGURO:
            candidato = cruce.candidatos[0]
            es_suyo = candidato.sayge.codigo == codigo_compartido(cruce.codigo_taqini)
            if usos[candidato.sayge.codigo] > 1 and not es_suyo:
                cruce.estado = Estado.DUDOSO
                candidato.motivo = "el mismo código SAYGE sirve para varios productos"
    return cruces
