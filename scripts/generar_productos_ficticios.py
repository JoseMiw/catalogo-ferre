import csv
import random
import re
from pathlib import Path

SEMILLA = 2026  # misma semilla -> mismo archivo en cada ejecución
TOTAL_PRODUCTOS = 200
PROBABILIDAD_SIN_CATEGORIA = 0.15
RUTA_SALIDA = Path(__file__).parent / "demo" / "productos_ficticios.csv"

# Mismas columnas y orden que el export real; la última no tiene nombre.
ENCABEZADOS = [
    "#",
    "Código",
    "Tipo Art.",
    "Categoría",
    "Artículo",
    "Cantidad",
    "Importe",
    "",
]

# Medidas en pulgadas, escritas con " (luego se varían a '' o sin comillas).
AGUA = ['1/2"', '3/4"', '1"']
DESAGUE = ['2"', '3"', '4"']
SIN_VARIANTE = [""]
SIN_MARCA = [""]

# Una plantilla es: (texto con {v} y {marca}, lista de variantes, lista de marcas).
Plantilla = tuple[str, list[str], list[str]]

CATALOGO: dict[str, list[Plantilla]] = {
    "TUBERIAS": [
        ("TUBO PVC SAP {v} X 5M {marca}", AGUA, ["PAVCO", "NICOLL"]),
        ("TUBO PVC DESAGUE {v} X 3M {marca}", DESAGUE, ["PAVCO", "NICOLL"]),
    ],
    "ACCESORIOS PVC": [
        ("CODO PVC {v} X 90 {marca}", AGUA + DESAGUE, ["PAVCO", "C&A"]),
        ("UNION PVC {v} MIXTA {marca}", AGUA, ["PAVCO", "C&A"]),
        ("TEE PVC {v} {marca}", AGUA + DESAGUE, ["PAVCO"]),
        ("ADAPTADOR PVC {v} CON ROSCA {marca}", AGUA, ["PAVCO", "C&A"]),
        ("TAPON PVC {v} CON ROSCA {marca}", AGUA, ["C&A"]),
    ],
    "PEGAMENTOS": [
        (
            "PEGAMENTO PARA PVC {v} {marca}",
            ["1/4 GALON", "1/16 GALON", "1/32 GALON"],
            ["OATEY", "PAVCO"],
        ),
    ],
    "GASFITERIA": [
        ("LLAVE DE PASO {v} {marca}", AGUA, ["C&A", "PRETUL"]),
        ("GRIFO PARA JARDIN {v} {marca}", ['1/2"', '3/4"'], ["C&A", "PRETUL"]),
        ("CINTA TEFLON {v} X 10M {marca}", ['1/2"', '3/4"'], ["PRETUL", ""]),
        ("TRAMPA PVC {v} {marca}", ['1 1/2"', '2"'], ["PAVCO"]),
    ],
    "DESATORADORES": [
        ("DESATORADOR DE JEBE {v} {marca}", ["CHICO", "GRANDE"], ["TRUPER", ""]),
        ("DESATORADOR LIQUIDO {v}", ["500ML", "1 LITRO"], SIN_MARCA),
        ("SONDA PARA DESAGUE {v} {marca}", ["5M", "10M"], ["TRUPER"]),
    ],
    "PINTURAS": [
        (
            "PINTURA LATEX {v} GALON {marca}",
            ["BLANCO", "MARFIL", "AZUL", "VERDE", "GRIS"],
            ["CPP", "VENCEDOR"],
        ),
        ("PINTURA ESMALTE {v} GALON {marca}", ["BLANCO", "NEGRO", "ROJO"], ["CPP"]),
        (
            "PINTURA EN SPRAY {v} {marca}",
            ["BLANCO", "NEGRO", "ROJO", "PLATEADO"],
            ["TEKNO", ""],
        ),
    ],
    "BROCHAS Y RODILLOS": [
        ("BROCHA {v} {marca}", ['1"', '2"', '3"', '4"'], ["TRUPER", "PRETUL"]),
        ("RODILLO {v} {marca}", ['6"', '9"'], ["TRUPER"]),
    ],
    "TORNILLOS": [
        (
            "TORNILLO AUTORROSCANTE {v}",
            ['6 X 1/2"', '8 X 1"', '8 X 1 1/2"', '10 X 2"'],
            SIN_MARCA,
        ),
        (
            "TORNILLO DRYWALL {v} BOLSA 100 UNIDADES",
            ['6 X 1"', '6 X 1 1/4"', '8 X 2"'],
            SIN_MARCA,
        ),
        (
            "PERNO HEXAGONAL {v} CON TUERCA",
            ['1/4" X 1"', '3/8" X 2"', '1/2" X 3"'],
            SIN_MARCA,
        ),
        (
            "TARUGO PLASTICO {v} BOLSA 100 UNIDADES",
            ['1/4"', '5/16"', '3/8"'],
            SIN_MARCA,
        ),
    ],
    "CLAVOS": [
        (
            "CLAVO PARA MADERA {v} BOLSA 1KG",
            ['1"', '1 1/2"', '2"', '2 1/2"', '3"', '4"'],
            SIN_MARCA,
        ),
        ("CLAVO PARA CONCRETO {v} BOLSA 1/2KG", ['1"', '2"', '3"'], SIN_MARCA),
    ],
    "HERRAMIENTAS MANUALES": [
        ("MARTILLO {v} {marca}", ["16 OZ", "20 OZ"], ["TRUPER", "STANLEY", "PRETUL"]),
        (
            "ALICATE {v} {marca}",
            ['UNIVERSAL 8"', 'DE CORTE 6"', 'PUNTA 6"'],
            ["TRUPER", "STANLEY"],
        ),
        (
            "DESARMADOR {v} {marca}",
            ['PLANO 1/4" X 4"', 'ESTRELLA 1/4" X 4"'],
            ["TRUPER", "STANLEY", "PRETUL"],
        ),
        ("WINCHA {v} {marca}", ["3M", "5M", "8M"], ["TRUPER", "STANLEY"]),
        ("LLAVE FRANCESA {v} {marca}", ['8"', '10"', '12"'], ["TRUPER", "PRETUL"]),
        ("SERRUCHO {v} {marca}", ['18"', '22"'], ["TRUPER"]),
    ],
    "HERRAMIENTAS ELECTRICAS": [
        ("TALADRO PERCUTOR {v} {marca}", ["600W", "800W"], ["TRUPER", "BOSCH"]),
        ("AMOLADORA {v} {marca}", ['4 1/2" 750W', '7" 2000W'], ["TRUPER", "BOSCH"]),
    ],
    "BROCAS Y DISCOS": [
        (
            "BROCA PARA CONCRETO {v} {marca}",
            ['1/4"', '5/16"', '3/8"', '1/2"'],
            ["TRUPER", "BOSCH"],
        ),
        ("BROCA PARA FIERRO {v} {marca}", ['1/8"', '1/4"', '3/8"'], ["TRUPER"]),
        (
            "DISCO DE CORTE PARA METAL {v} {marca}",
            ['4 1/2"', '7"'],
            ["TRUPER", "BOSCH"],
        ),
    ],
    "ABRASIVOS": [
        ("LIJA DE AGUA N° {v}", ["80", "100", "150", "220", "400"], SIN_MARCA),
        ("LIJA PARA FIERRO N° {v}", ["36", "60", "80"], SIN_MARCA),
    ],
    "ELECTRICIDAD": [
        ("CABLE THW {v} AWG X METRO {marca}", ["10", "12", "14"], ["INDECO", "CELSA"]),
        ("INTERRUPTOR SIMPLE {marca}", SIN_VARIANTE, ["BTICINO", "PRETUL"]),
        ("TOMACORRIENTE DOBLE {marca}", SIN_VARIANTE, ["BTICINO", "PRETUL"]),
        ("ENCHUFE {v} {marca}", ["2 PATAS", "3 PATAS"], ["PRETUL"]),
        ("EXTENSION ELECTRICA {v} {marca}", ["3M", "5M"], ["PRETUL", "TRUPER"]),
    ],
    "ILUMINACION": [
        (
            "FOCO LED {v} LUZ BLANCA {marca}",
            ["9W", "12W", "15W"],
            ["PHILIPS", "OPALUX"],
        ),
        ("FLUORESCENTE LED {v} {marca}", ["18W", "36W"], ["PHILIPS"]),
    ],
    "CINTAS": [
        ("CINTA AISLANTE {v} {marca}", ["NEGRO", "ROJO", "AZUL"], ["PRETUL", "TRUPER"]),
        ("CINTA MASKING {v} {marca}", ['3/4"', '1"', '2"'], ["PEGAFAN", "TRUPER"]),
        ("CINTA DE EMBALAJE {v} {marca}", ["TRANSPARENTE", "MARRON"], ["PEGAFAN"]),
    ],
    "ADHESIVOS Y SELLADORES": [
        ("SILICONA TRANSPARENTE {v} {marca}", ["280ML", "85G"], ["SIKA", "TEKBOND"]),
        ("PEGAMENTO INSTANTANEO {v} {marca}", ["3G", "20G"], ["TEKBOND"]),
        ("PEGAMENTO DE CONTACTO {v} {marca}", ["1/4 GALON", "1/16 GALON"], ["TEROKAL"]),
    ],
    "CERRAJERIA": [
        ("CANDADO {v} {marca}", ["30MM", "40MM", "50MM"], ["FORTE", "TRUPER"]),
        (
            "CERRADURA PARA PUERTA {v} {marca}",
            ["DE PERILLA", "DE SOBREPONER"],
            ["FORTE", "CANTOL"],
        ),
        ("BISAGRA {v}", ['3"', '3 1/2"', '4"'], SIN_MARCA),
    ],
    "JARDINERIA": [
        ("MANGUERA {v} X 15M {marca}", ['1/2"', '3/4"'], ["TRUPER", "PRETUL"]),
        ("PALA {v} {marca}", ["CUCHARA", "RECTA"], ["TRUPER"]),
        ("RASTRILLO {v} {marca}", ["14 DIENTES", "16 DIENTES"], ["TRUPER"]),
    ],
    "SEGURIDAD": [
        (
            "GUANTE {v} {marca}",
            ["DE CUERO", "DE NITRILO", "DE JEBE"],
            ["TRUPER", "PRETUL"],
        ),
        ("LENTE DE SEGURIDAD {v} {marca}", ["CLARO", "OSCURO"], ["TRUPER"]),
        ("CASCO DE SEGURIDAD {v}", ["BLANCO", "AMARILLO"], SIN_MARCA),
        ("MASCARILLA {v}", ["DESCARTABLE", "CON FILTRO"], SIN_MARCA),
    ],
    "LIMPIEZA": [
        ("ESCOBA {v}", ["DE PAJA", "PLASTICA"], SIN_MARCA),
        ("RECOGEDOR DE BASURA {v}", ["CON MANGO", "SIMPLE"], SIN_MARCA),
        ("BALDE {v}", ["12 LITROS", "20 LITROS"], SIN_MARCA),
    ],
}

# Abreviaturas como las del export real (palabra completa -> abreviatura).
ABREVIATURAS = {
    "TORNILLO": "TORN",
    "PINTURA": "PINT",
    "PEGAMENTO": "PEGAM",
    "DESATORADOR": "DESATORAD",
    "GALON": "GL",
    "BOLSA": "BSA",
    "BLANCO": "BCO",
    "UNIDADES": "UND",
    "CON ROSCA": "C/R",
    "CON TUERCA": "C/T",
}
PROBABILIDAD_ABREVIAR = 0.6

# Siglas de proveedor INVENTADAS (las reales nunca van al repo público).
SIGLAS_PROVEEDOR = ["KTL", "MXR", "DSN"]
PROBABILIDAD_SIGLA = 0.3

PROBABILIDAD_ESPACIO_DOBLE = 0.4
FORMAS_DE_PULGADA = ['"', "''", ""]  # 1/2"  1/2''  1/2


def todas_las_combinaciones() -> list[tuple[str, str]]:
    """Devuelve todos los pares (categoría, nombre limpio) posibles del catálogo."""
    combinaciones: list[tuple[str, str]] = []
    for categoria, plantillas in CATALOGO.items():
        for plantilla, variantes, marcas in plantillas:
            for variante in variantes:
                for marca in marcas:
                    nombre = plantilla.format(v=variante, marca=marca)
                    # split() + join() quita los espacios sobrantes de un {v} o
                    # {marca} vacío: "BALDE  12 LITROS " -> "BALDE 12 LITROS".
                    combinaciones.append((categoria, " ".join(nombre.split())))
    return combinaciones


def generar_codigo(rng: random.Random) -> str:
    """Inventa un código de uno de los tres tipos que hay en el export real."""
    tipo = rng.random()  # número al azar entre 0 y 1
    if tipo < 0.5:
        return f"{rng.choice('MPT')}{rng.randint(1000, 9999)}"  # interno: M4821
    if tipo < 0.8:
        return f"{rng.randint(1, 99999):06d}"  # con ceros a la izquierda: 004512
    # EAN de 13 dígitos. El prefijo 20 es de uso interno, no choca con productos reales.
    return f"20{rng.randint(0, 10**11 - 1):011d}"


def ensuciar_nombre(nombre: str, rng: random.Random) -> str:
    """Aplica al nombre limpio los defectos típicos del export real."""
    # 1. Abreviaturas. \b es "borde de palabra": evita tocar parte de otra palabra.
    for palabra, abreviatura in ABREVIATURAS.items():
        if rng.random() < PROBABILIDAD_ABREVIAR:
            nombre = re.sub(rf"\b{palabra}\b", abreviatura, nombre)

    # 2. Cada " de pulgada se escribe de una forma distinta: ", '' o nada.
    partes = nombre.split('"')
    nombre = partes[0]
    for parte in partes[1:]:
        nombre += rng.choice(FORMAS_DE_PULGADA) + parte

    # 3. Sigla de proveedor pegada al final.
    if rng.random() < PROBABILIDAD_SIGLA:
        nombre += " " + rng.choice(SIGLAS_PROVEEDOR)

    # 4. Un espacio doble o triple en una posición al azar.
    if rng.random() < PROBABILIDAD_ESPACIO_DOBLE:
        espacios = [i for i, letra in enumerate(nombre) if letra == " "]
        if espacios:
            i = rng.choice(espacios)
            nombre = nombre[:i] + rng.choice(["  ", "   "]) + nombre[i + 1 :]

    return nombre


def generar_filas(total: int, semilla: int) -> list[list[str]]:
    """Arma las filas del CSV: productos distintos, con códigos sin repetir."""
    rng = random.Random(semilla)
    combinaciones = todas_las_combinaciones()
    if total > len(combinaciones):
        raise ValueError(
            f"Se pidieron {total} productos y el catálogo solo tiene "
            f"{len(combinaciones)} combinaciones."
        )
    rng.shuffle(combinaciones)

    codigos_usados: set[str] = set()
    filas: list[list[str]] = []
    for numero, (categoria, nombre) in enumerate(combinaciones[:total], start=1):
        codigo = generar_codigo(rng)
        while codigo in codigos_usados:
            codigo = generar_codigo(rng)
        codigos_usados.add(codigo)

        if rng.random() < PROBABILIDAD_SIN_CATEGORIA:
            categoria = ""

        # Datos comerciales inventados: existen solo para que
        # el importador los descarte.
        cantidad = rng.randint(1, 120)
        importe = cantidad * rng.uniform(1.5, 80)

        filas.append(
            [
                str(numero),
                codigo,
                "PRODUCTO",
                categoria,
                ensuciar_nombre(nombre, rng),
                str(cantidad),
                f"{importe:.2f}",
                "Ventas",
            ]
        )
    return filas


def guardar_csv(filas: list[list[str]], ruta: Path) -> None:
    """Escribe el CSV con encabezados.

    utf-8-sig hace que Excel muestre bien las tildes.
    """
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", encoding="utf-8-sig", newline="") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(ENCABEZADOS)
        escritor.writerows(filas)


def main() -> None:
    filas = generar_filas(TOTAL_PRODUCTOS, SEMILLA)
    guardar_csv(filas, RUTA_SALIDA)
    print(f"Se generaron {len(filas)} productos en {RUTA_SALIDA}")


if __name__ == "__main__":
    main()
