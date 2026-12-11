# CatalogoFerre — Requerimientos

Versión: 7 de diciembre de 2026 · Autor: José Miguel

## Contexto y problema

El catálogo permite que el vendedor del local de Yungay encuentre en segundos cualquier producto que pide un cliente y se lo muestre en pantalla con imagen, código y nombre.

- **Problema.** En mostrador el cliente describe el producto con sus palabras ("tubo de 3/4", "algo para destapar el desagüe"). El sistema del local (SAYGE) es antiguo, busca solo por texto exacto y no muestra imágenes.
- **Usuarios.** Los vendedores del local de Yungay, desde celular o tablet, de pie en mostrador. El cliente ve la pantalla.
- **Doble propósito.** Es una herramienta real para el negocio y un proyecto de portafolio en GitHub de 3 semanas.
- **Relación con la tesis.** Puede integrarse después como módulo del sistema de gestión de la ferretería, que es un proyecto aparte.

## Alcance

El MVP cubre buscar y ver productos del local de Yungay; todo lo que mueva dinero, stock o usuarios queda fuera.

| Entra en el MVP | Fuera de alcance |
| --- | --- |
| Buscador híbrido (texto + IA) con resultados en tarjetas | Ventas, caja, precios |
| Filtros por grupo y por marca | Stock e inventario |
| Vista de detalle con imagen grande y zoom | Usuarios y roles (solo un admin) |
| Búsqueda por voz (opcional, si sobra tiempo) | Sincronización en tiempo real con SAYGE o Taqini |
| Panel admin: importar Excel/CSV y subir imágenes | El local de Faucett |
| Diseño mobile-first para celular y tablet | Escaneo de código de barras |
| Vitrina en TV: video para USB y página `/vitrina` | |

**Dos versiones.** El repositorio público usa ~200 productos ficticios generados por script. La versión con datos reales se despliega aparte, en privado, y ningún dato real del negocio se sube a GitHub.

## Qué se muestra

Cada producto se muestra solo con imagen, código y nombre; precio, stock, proveedor y ventas nunca aparecen, porque el cliente ve la pantalla.

| Pantalla | Qué muestra |
| --- | --- |
| Tarjeta de resultado | Imagen grande (ocupa la mayor parte), código, nombre limpio |
| Detalle | Imagen grande con zoom, código, nombre limpio; grupo y marca en letra pequeña si se conocen |
| Encima de los resultados | Barra de búsqueda (con micrófono), filtro de grupo, filtro de marca |
| Nunca | Precio, costo, stock, proveedor, cantidades vendidas |

- **Código mostrado.** El de SAYGE cuando exista; mientras tanto, el de Taqini.
- **Nombre limpio.** Sin espacios dobles, sin siglas de proveedor ni códigos sueltos, con pulgadas unificadas y abreviaturas expandidas. Ejemplo: `UNION   3/4'' MIXTA PAVCO PVC ASS` → Unión 3/4" mixta PVC Pavco.
- **Imágenes nítidas.** Cada imagen se guarda en dos tamaños WebP: miniatura para las tarjetas y grande para el detalle. Sin foto propia, se muestra la imagen genérica del grupo.

## Requerimientos funcionales

Son 14 requerimientos: 7 del vendedor en mostrador, 6 del administrador y 1 de la vitrina en TV.

| ID | Requerimiento | Usuario | Prioridad |
| --- | --- | --- | --- |
| RF-01 | Buscar productos escribiendo texto libre y ver resultados en tarjetas ordenados por relevancia | Vendedor | Alta |
| RF-02 | La búsqueda entiende medidas en cualquier forma (3/4, ¾, 3/4", "tres cuartos") | Vendedor | Alta |
| RF-03 | La búsqueda entiende sinónimos locales y abreviaturas (empalme = unión, PINT = pintura) y tolera errores de tipeo | Vendedor | Alta |
| RF-04 | La búsqueda encuentra productos por descripción aunque el nombre no coincida ("algo para destapar desagüe") | Vendedor | Alta |
| RF-05 | Filtrar resultados por grupo y por marca | Vendedor | Media |
| RF-06 | Ver el detalle de un producto con imagen grande y zoom | Vendedor | Alta |
| RF-07 | Buscar dictando por voz | Vendedor | Baja |
| RF-08 | Iniciar sesión como administrador para acceder al panel | Admin | Alta |
| RF-09 | Importar productos desde Excel/CSV: crea los nuevos y actualiza los existentes por código Taqini, ignora precio/stock/ventas y muestra las filas con error | Admin | Alta |
| RF-10 | Subir la imagen de un producto; el sistema genera miniatura y versión grande en WebP | Admin | Alta |
| RF-11 | Cargar un archivo de equivalencias `codigo_taqini, codigo_sayge` para mostrar el código de SAYGE | Admin | Media |
| RF-12 | Seleccionar y ordenar los productos que pasan en la vitrina (20 a 50) | Admin | Media |
| RF-13 | Página `/vitrina` a pantalla completa que rota los productos en bucle con imagen, código y nombre | Vitrina en TV | Media |
| RF-14 | Exportar las diapositivas de la vitrina como video MP4 o imágenes 1920×1080 para USB | Admin | Media |

## Requerimientos no funcionales

Lo que más pesa es la rapidez en mostrador y que ningún dato sensible del negocio salga del local.

| ID | Requerimiento | Medida |
| --- | --- | --- |
| RNF-01 | Rendimiento | La búsqueda responde en menos de 1 s con el servicio despierto, para ~5,000 productos |
| RNF-02 | Usabilidad | Mobile-first; botones y tarjetas cómodos al tacto en celular y tablet (2–3 tarjetas por fila en tablet) |
| RNF-03 | Calidad de imagen | Miniatura y versión grande en WebP; la imagen se ve nítida en el detalle |
| RNF-04 | Privacidad | La base de datos nunca guarda precio, costo, stock, proveedor ni ventas; el Excel real nunca entra al repositorio |
| RNF-05 | Seguridad | Solo el admin autenticado puede importar o subir imágenes; las claves van en variables de entorno |
| RNF-06 | Costo | Funciona en los planes gratis de Supabase, Render y Vercel |
| RNF-07 | Calidad del código | Tests automáticos y CI en GitHub Actions; commits progresivos |
| RNF-08 | Calidad de búsqueda | Un set de ~30 consultas reales con su producto esperado mide los aciertos de cada tipo de búsqueda |

**Limitación conocida del plan gratis.** Render apaga el servicio tras 15 minutos sin tráfico y tarda cerca de un minuto en despertar. Supabase pausa el proyecto tras una semana sin actividad. Para la demo es aceptable; para el uso real se evaluará el plan pagado de Render (~US$7/mes).

## Datos de origen

Los productos reales salen del export de otro sistema de la ferretería (Taqini), porque el sistema del local (SAYGE) no permite exportar; ambos tienen prácticamente los mismos productos.

| Columna del Excel | Uso |
| --- | --- |
| Código | Se guarda como `codigo_taqini`, siempre como texto |
| Categoría | Se guarda como `categoria_origen` y se asigna a un grupo |
| Artículo | Nombre original; de él salen el nombre limpio, la marca y el texto de búsqueda |
| Cantidad, Importe | Se descartan al leer |
| #, Tipo Art., última columna | Se descartan (no aportan) |

**Hallazgos que definen el diseño.**

- **Dos tipos de código.** Códigos internos (`M8213`, `013951`) y códigos de barras EAN de 12–13 dígitos. Los que empiezan con cero exigen leer la columna como texto.
- **Nombres muy abreviados.** `TORN`, `PINT`, `PEGAM`, `DESATORAD`, `S/T`, `C/R`, `GL`, `BSA`, `BCO`. Muchos nombres tienen espacios dobles.
- **Medidas en varias formas.** Fracciones escritas como `1/2''`, `1/2"` o `1/2`.
- **Siglas de proveedor dentro del nombre.** No son marcas y se quitan del nombre mostrado.
- **Marca dentro del nombre.** No hay columna de marca; se detecta con una lista de marcas conocidas (Truper, C&A, Pavco, Pretul…).
- **Categorías.** ~80 categorías distintas y ~15% de productos sin categoría.

**Reglas del importador.**

1. Lee `Código` como texto; descarta Cantidad, Importe y columnas sin uso.
2. Crea o actualiza por `codigo_taqini` (upsert).
3. Asigna grupo por categoría; sin categoría, por palabras clave del nombre; si nada encaja, "Otros".
4. Detecta la marca con una lista de marcas conocidas; si no la encuentra, queda vacía.
5. Genera el nombre limpio y el texto normalizado de búsqueda.
6. Muestra al final cuántas filas se cargaron y cuáles fallaron.

Los embeddings se calculan con un script en la PC del admin, no en Render, porque 0.1 CPU no alcanza para 5,000 productos.

## Modelo de datos

Son 4 tablas en PostgreSQL (Supabase) con la extensión pgvector; el producto guarda dos códigos y ningún dato comercial.

```sql
grupo    (id, nombre, imagen_generica_url)               -- ~12 grupos para filtro e imagen genérica
marca    (id, nombre UNIQUE)                             -- Truper, Pavco, C&A…
producto (id,
          codigo_taqini UNIQUE NOT NULL,                 -- clave para re-importar
          codigo_sayge,                                  -- el que se muestra; vacío al inicio
          nombre_original, nombre_mostrar,
          categoria_origen,                              -- texto tal como viene de Taqini
          grupo_id → grupo, marca_id → marca (puede ser NULL),
          imagen_url, imagen_miniatura_url, activo,
          en_vitrina, orden_vitrina,                     -- selección para la TV
          texto_normalizado,                             -- para búsqueda por texto + pg_trgm
          embedding vector(384),                         -- para búsqueda semántica
          actualizado_en)
sinonimo (id, termino, canonico, tipo)                   -- tipo: 'sinonimo' | 'abreviatura'
```

| Decisión | Por qué |
| --- | --- |
| Sin columnas de stock ni precio | Minimización de datos: lo que no se muestra no se guarda |
| `codigo_taqini` UNIQUE + `codigo_sayge` opcional | Se re-importa por Taqini; en pantalla se muestra `COALESCE(codigo_sayge, codigo_taqini)` |
| Tabla `marca` aparte | Evita duplicados como "TRUPER" / "Truper" en el filtro |
| `grupo` en vez de las ~80 categorías | Un filtro usable en mostrador y solo ~12 imágenes genéricas |
| `nombre_original` y `nombre_mostrar` | El cliente ve el nombre limpio; la búsqueda también usa el original ("pint spray") |
| Sinónimos y abreviaturas en una tabla con `tipo` | Una sola fuente para la normalización, editable sin tocar código |
| Sin índice vectorial (HNSW) | Comparar contra 5,000 vectores toma milisegundos; el índice se justifica con cientos de miles |
| Sin tabla de stock por local | YAGNI: con un solo local no hace falta |

## Búsqueda híbrida

La búsqueda combina texto normalizado (exacta, rápida, entiende medidas y abreviaturas) con embeddings (entiende intención), y un set de pruebas mide cuánto aporta cada una.

1. **Normalizar la consulta y los nombres.** Minúsculas, sin tildes, espacios simples. Medidas unificadas: `3/4''`, `3/4"`, `¾`, `0.75"` y "tres cuartos" → `3/4`. Abreviaturas expandidas (`torn` → tornillo) y sinónimos llevados al término canónico (empalme → unión).
2. **Búsqueda por texto.** Full-text de PostgreSQL sobre `texto_normalizado`, más `pg_trgm` para tolerar errores de tipeo ("tuvo pbc" → tubo pvc). Si la consulta es un código exacto, ese producto va primero.
3. **Búsqueda semántica.** La consulta se convierte en un vector con un modelo multilingüe (paraphrase-multilingual-MiniLM-L12-v2, 384 dimensiones, cuantizado a 8 bits) que corre con onnxruntime + sentencepiece y se compara por distancia coseno con los vectores de los productos.
4. **Combinar.** Los dos rankings se unen con Reciprocal Rank Fusion (RRF): suma puntajes según la posición en cada lista, sin calibrar escalas distintas.
5. **Filtrar.** Grupo y marca se aplican sobre el resultado combinado.

**Cómo se mide.** Un archivo con ~30 consultas reales de mostrador y el producto que debería salir. Un test calcula el porcentaje de aciertos en el top 5 para texto solo, semántica sola e híbrida. Ese número va al README.

**Por qué no text-to-SQL.** Para un catálogo, la búsqueda híbrida es más rápida, más barata (no llama a un LLM en cada consulta) y no puede generar consultas peligrosas.

## Arquitectura y despliegue

Tres piezas desplegadas por separado (frontend en Vercel, API en Render, datos e imágenes en Supabase) y un trabajo pesado que corre en la PC del admin.

```mermaid
flowchart LR
    U["Celular o tablet<br/>vendedor o admin"] -->|HTTPS| F["Frontend · Vercel<br/>React + Tailwind"]
    F -->|JSON| A["API · Render<br/>FastAPI + onnxruntime"]
    A -->|SQL| PG
    PC["PC del admin<br/>importador + embeddings"] -->|carga datos| PG
    subgraph S["Supabase"]
        PG["PostgreSQL<br/>pgvector · pg_trgm"]
        ST["Storage<br/>imágenes WebP"]
    end
```

El vendedor busca desde el navegador; el frontend llama a la API, que vectoriza solo la consulta y consulta PostgreSQL. Las imágenes se cargan directo desde Supabase Storage. Importar el Excel y calcular los 5,000 embeddings se hace con scripts en la PC del admin.

| Componente | Tecnología | Plan |
| --- | --- | --- |
| Frontend | React + Tailwind, Web Speech API para voz | Vercel gratis |
| API | Python 3.14 + FastAPI, onnxruntime + sentencepiece; el modelo se descarga en el build (`scripts/descargar_modelo.py`), sin Docker | Render gratis (512 MB, 0.1 CPU) |
| Base de datos | PostgreSQL + pgvector + pg_trgm | Supabase gratis (500 MB) |
| Imágenes | Supabase Storage, WebP en dos tamaños | Supabase gratis (1 GB) |
| CI | GitHub Actions: tests y lint en cada push | Gratis |

Dos proyectos de Supabase (el plan gratis permite 2 activos): uno para la demo pública con datos ficticios y otro privado con los datos reales.

## Plan por semanas

Tres semanas: datos y búsqueda por texto, luego IA e interfaz, luego panel, vitrina, deploy y presentación.

| Semana | Entregables | Requerimientos |
| --- | --- | --- |
| 1 – Datos y búsqueda básica | Repo y estructura; esquema en Supabase; script de 200 productos ficticios; importador; normalización de medidas, abreviaturas y sinónimos; API `/buscar` por texto con pg_trgm; primeros tests | RF-01, RF-02, RF-03, RF-09 |
| 2 – IA e interfaz | Script de embeddings; búsqueda semántica y fusión RRF; set de 30 consultas y medición; frontend React + Tailwind con tarjetas, filtros y detalle; voz si sobra tiempo | RF-04 a RF-07 |
| 3 – Pulido y entrega | Login admin; panel de importación y subida de imágenes; carga de equivalencias SAYGE; vitrina en TV (selección, página `/vitrina`, exportación para USB); deploy en Render y Vercel; GitHub Actions; README con GIF, métricas y demo | RF-08, RF-10 a RF-14 |

En paralelo, fuera del código: fotos de los 100 productos más pedidos y respuestas del personal del local.

## Decisiones y pendientes

El diseño está cerrado salvo los códigos de SAYGE, que no bloquean el desarrollo porque el repo público usa datos ficticios.

| Decisión tomada | Motivo |
| --- | --- |
| Solo el local de Yungay | El catálogo se pidió para ese mostrador |
| No se muestra ni se guarda stock ni precio | Pedido del encargado: es información del negocio |
| Datos desde el export de Taqini | SAYGE no exporta; ambos tienen los mismos productos |
| Código de Taqini hasta tener el de SAYGE | Permite avanzar sin esperar; el cambio es una carga de equivalencias |
| Búsqueda híbrida, no text-to-SQL | Más rápida, barata y segura para un catálogo |
| Embeddings calculados fuera de Render | 0.1 CPU del plan gratis no alcanza para 5,000 productos |
| Modelo cuantizado a 8 bits, sin fastembed | Con fastembed la API llegaba a ~680 MB y con el modelo de 32 bits el pico al cargar era ~490 MB; el plan gratis da 512 MB. Cuantizado, el pico es ~360 MB y la búsqueda sigue en 28/30 |

**Pendientes.**

- [ ] Preguntar si SAYGE guarda códigos de barras (permitiría emparejar muchos productos automáticamente)
- [ ] Preguntar si SAYGE puede imprimir un listado de productos (PDF → extracción y emparejamiento automático por nombre)
- [ ] Preguntar cómo buscan hoy y qué productos cuesta encontrar (sinónimos reales)
- [ ] Revisar con el encargado la agrupación de categorías en ~12 grupos
- [ ] Confirmar con el encargado la lista de 100 productos a fotografiar
- [ ] Ver marca y modelo de la TV y elegir los productos de la vitrina
- [x] Definir el nombre del proyecto y del repositorio: CatalogoFerre
