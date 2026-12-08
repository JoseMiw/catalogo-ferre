"""Preparación de productos para importar: de una fila del archivo a las columnas
de la tabla producto. No toca la base de datos (eso lo hace el importador).
"""

from dataclasses import dataclass, field

from app.services.clasificacion import ReglaGrupo, asignar_grupo, detectar_marca
from app.services.lectura import FilaProducto
from app.services.nombres import nombre_para_mostrar, quitar_palabras
from app.services.normalizacion import normalizar_texto


@dataclass
class ReglasImportacion:
    """Todo lo que el importador carga una sola vez antes de recorrer las filas."""

    marcas: list[str] = field(default_factory=list)  # tabla marca
    grupos: list[ReglaGrupo] = field(default_factory=list)  # grupos.json
    abreviaturas: dict[str, str] = field(default_factory=dict)  # tabla sinonimo
    sinonimos: dict[str, str] = field(default_factory=dict)  # tabla sinonimo
    palabras_proveedor: list[str] = field(default_factory=list)  # .env


@dataclass
class ProductoPreparado:
    """Un producto listo para guardar. Grupo y marca van por nombre; el
    importador los convierte en grupo_id y marca_id."""

    codigo_taqini: str
    nombre_original: str
    nombre_mostrar: str
    categoria_origen: str | None
    grupo: str
    marca: str | None
    texto_normalizado: str


def _sin_repetidas(texto: str) -> str:
    """Quita las palabras repetidas, dejando cada una en su primera posición."""
    # dict.fromkeys crea un diccionario con las palabras como claves: las claves
    # no se repiten y conservan el orden en que aparecieron.
    return " ".join(dict.fromkeys(texto.split()))


def preparar_producto(
    fila: FilaProducto, reglas: ReglasImportacion
) -> ProductoPreparado:
    """Aplica en orden: proveedor fuera, marca, grupo, nombre y texto de búsqueda."""
    # 1. El proveedor sale primero, para que no llegue a ninguna columna.
    articulo = quitar_palabras(fila.articulo, reglas.palabras_proveedor)

    # 2. Marca y grupo. Para el grupo valen abreviaturas y sinónimos
    #    ("EMPALME" se reconoce como "union").
    diccionario = {**reglas.abreviaturas, **reglas.sinonimos}
    marca = detectar_marca(articulo, reglas.marcas)
    grupo = asignar_grupo(fila.categoria, articulo, reglas.grupos, diccionario)

    # 3. Nombre para mostrar: solo abreviaturas, nunca sinónimos.
    nombre_mostrar = nombre_para_mostrar(
        articulo,
        codigo=fila.codigo,
        marca=marca,
        abreviaturas=reglas.abreviaturas,
    )

    # 4. Texto de búsqueda: nombre limpio + original, sin palabras repetidas.
    texto = normalizar_texto(f"{nombre_mostrar} {articulo}", diccionario)

    return ProductoPreparado(
        codigo_taqini=fila.codigo,
        nombre_original=articulo,
        nombre_mostrar=nombre_mostrar,
        categoria_origen=fila.categoria,
        grupo=grupo,
        marca=marca,
        texto_normalizado=_sin_repetidas(texto),
    )
