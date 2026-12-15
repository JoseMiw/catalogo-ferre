# CatalogoFerre

[![CI](https://github.com/JoseMiw/catalogo-ferre/actions/workflows/ci.yml/badge.svg)](https://github.com/JoseMiw/catalogo-ferre/actions/workflows/ci.yml)

Catálogo con **búsqueda inteligente** para el mostrador de una ferretería. El vendedor escribe
o dicta lo que pide el cliente ("tubo de 3/4", "algo para destapar el desagüe", "candao forte")
y ve tarjetas con **foto, código y nombre**. Incluye una **vitrina** que pasa productos en bucle
en una TV de la tienda.

**Demo en vivo:** [catálogo](https://catalogo-ferre.vercel.app) ·
[vitrina para TV](https://catalogo-ferre.vercel.app/vitrina)

> La API corre en el plan gratis de Render, que se duerme tras 15 minutos sin uso:
> **la primera búsqueda puede tardar hasta un minuto**. Las siguientes, menos de un segundo.
>
> Todos los productos de este repositorio son **ficticios** (~200, generados por un script).

![Búsqueda por medida y por descripción](docs/img/busqueda.gif)

## Qué hace

- **Búsqueda tolerante** a cómo se habla en el mostrador:
  - medidas: `3/4`, `tres cuartos`, `3/4"` y `¾` son lo mismo;
  - abreviaturas y sinónimos: `pint latex bco` encuentra "Pintura látex blanco";
  - errores de tipeo: `martiyo`, `candao`;
  - códigos, con ceros a la izquierda incluidos;
  - **descripciones**: "para proteger las manos" encuentra guantes, aunque el nombre no diga "manos".
- **Búsqueda por voz** desde el celular (Web Speech API).
- **Filtros** por grupo y marca, y detalle con foto grande y zoom.
- **Panel de administración** (`/admin`, con login):
  - importar productos desde Excel o CSV, con **revisión previa** antes de guardar;
  - subir fotos, que se convierten a WebP en dos tamaños;
  - cargar códigos de un segundo sistema con una plantilla descargable;
  - elegir y ordenar los productos de la vitrina.
- **Vitrina para TV** (`/vitrina`): pantalla completa, un producto cada 8 segundos, se
  actualiza sola y, si se corta la conexión, sigue con la última lista.

<p align="center">
  <img src="docs/img/vitrina.png" alt="Vitrina en la TV" width="49%">
  <img src="docs/img/admin.png" alt="Panel de administración" width="49%">
</p>

## Métricas

**Calidad de la búsqueda.** 30 consultas de mostrador en 6 categorías (5 cada una), con el
producto que debería salir. Acierto = el producto esperado aparece entre los 5 primeros.

| Categoría | Ejemplo | Solo texto | Solo IA | Texto + IA | **Texto + usos + IA** |
|---|---|:-:|:-:|:-:|:-:|
| Medidas | `llave de paso tres cuartos` | 5/5 | 1/5 | 5/5 | **5/5** |
| Sinónimos y abreviaturas | `pegam p/ pvc` | 5/5 | 2/5 | 5/5 | **5/5** |
| Errores de tipeo | `tuvo pbc desague` | 5/5 | 2/5 | 5/5 | **5/5** |
| Códigos | `011038` | 5/5 | 0/5 | 5/5 | **5/5** |
| Marcas | `foco philips 9w` | 5/5 | 3/5 | 5/5 | **5/5** |
| Descripciones | `para proteger las manos` | 1/5 | 3/5 | 3/5 | **5/5** |
| **Total** | | 26/30 (87%) | 11/30 (37%) | 28/30 (93%) | **30/30** |

Cada método falla en cosas distintas: el texto no entiende descripciones y la IA no entiende
medidas ni códigos. Combinados aciertan más que cualquiera por separado.

El 30/30 hay que leerlo con cuidado: la tabla de usos incluye las mismas descripciones que se
evalúan, así que muestra que la tabla funciona, no que el sistema entienda cualquier frase. Para
las descripciones que no están en la tabla, la referencia es la columna "Texto + IA".

La última columna se reproduce con
`python scripts/evaluar_busqueda.py --modo hibrida` (las consultas están en
[`scripts/demo/consultas.json`](scripts/demo/consultas.json)).

**Recursos.**

| Qué | Valor |
|---|---|
| Memoria de la API en el pico (con el modelo de IA cargado) | ~360 MB, dentro de los 512 MB del plan gratis |
| Tiempo de búsqueda en Render | 0.2–0.4 s por texto; ~1 s cuando usa la IA |
| JavaScript que descarga el catálogo (comprimido) | 87 KB |
| Tests | 241 (pytest), sin base de datos ni internet |

## Cómo funciona la búsqueda

```
lo que escribe o dicta el vendedor
      │
      ▼
Texto: normaliza medidas, abreviaturas y sinónimos
       + búsqueda de texto completo + parecido de letras (pg_trgm)
      │
      ├─► ¿es un código, o nombra un producto ("tubo 3/4")?
      │        └─► se muestran los resultados del texto
      │
      └─► si no, es una descripción o tiene errores de tipeo:
               1. Usos: una tabla dice qué sirve para qué ("destapar" → desatorador).
                  Si la frase coincide, esos productos van primero.
               2. IA: convierte la consulta en un vector de 384 números (embedding)
                  y busca los productos con el vector más parecido (pgvector).
                  Se combina con el texto usando Reciprocal Rank Fusion (RRF).
```

Los embeddings de los productos se calculan una sola vez, en local, con
`scripts/generar_embeddings.py`. La API solo vectoriza la consulta. Si la IA no encuentra
nada suficientemente parecido (por ejemplo, `asdfgh`), no se muestran resultados de relleno.

## Decisiones técnicas

- **Modelo de IA cuantizado, sin PyTorch ni fastembed.** La primera versión de la API usaba
  ~680 MB y Render la apagaba por falta de memoria. Corrí el modelo directamente con
  `onnxruntime` y el tokenizador `sentencepiece`, y usé la versión cuantizada a 8 bits.
  La memoria bajó a ~360 MB y la búsqueda siguió en 28/30.
- **Sin índice vectorial.** Con ~5,000 productos, comparar contra todos tarda milisegundos;
  un índice HNSW agregaría complejidad sin beneficio.
- **Búsqueda híbrida y no text-to-SQL.** Es predecible, rápida, barata y medible con un test.
- **Tabla de usos delante de la IA.** El modelo es pequeño y los nombres de ferretería vienen
  abreviados ("DESATORAD LIQ 1 LT"), así que con descripciones fallaba seguido. Lo frecuente se
  resuelve con una tabla editable, sin tocar código, y la IA queda para lo que nadie previó.
- **Cruce de dos sistemas sin código en común.** Un script local empareja los productos por
  nombre, medidas y código de fábrica. Ante la duda no decide: separa los casos dudosos para que
  los revise una persona.
- **Login sin guardar contraseñas.** El login lo hace Supabase Auth; la API solo verifica la
  firma del token (JWT ES256) con la clave pública del proyecto y comprueba que sea el admin.
- **Importación con revisión previa.** "Revisar" corre todo dentro de una transacción y la
  deshace, así que muestra exactamente qué cambiaría sin guardar nada.
- **Code splitting.** El panel admin y la librería de login se descargan solo al entrar a
  `/admin`: el catálogo pasó de 506 KB a 272 KB.
- **Datos sensibles fuera por diseño.** El importador descarta precios, costos, stock y
  proveedores al leer: nunca llegan a la base.

## Stack

| Parte | Tecnología |
|---|---|
| Frontend | React 19, Vite, Tailwind CSS 4, React Router → Vercel |
| API | Python 3.14, FastAPI, psycopg 3 → Render |
| Base de datos | PostgreSQL en Supabase, con `pgvector` y `pg_trgm` |
| IA | `paraphrase-multilingual-MiniLM-L12-v2` (ONNX, 8 bits) con `onnxruntime` |
| Imágenes | Pillow (WebP) → Supabase Storage |
| Login | Supabase Auth + PyJWT |
| Calidad | pytest, ruff, oxlint, GitHub Actions |

```
Navegador ──► Vercel (React) ──► Render (FastAPI + modelo) ──► Supabase (PostgreSQL + Storage)
```

## Correrlo en local

Requisitos: Python 3.14, Node.js 24 y un proyecto gratis de [Supabase](https://supabase.com).

**1. Base de datos.** En el SQL Editor de Supabase, ejecuta en orden los archivos de
[`db/migrations/`](db/migrations/) (`001_...` a `007_...`).

**2. API.**

```bash
python -m venv .venv
.venv\Scripts\activate            # en Linux/Mac: source .venv/bin/activate
python -m pip install -r requirements-dev.txt

cp .env.example .env              # y completa los valores (lo explica el mismo archivo)

python scripts/descargar_modelo.py                     # el modelo de IA (~120 MB)
python scripts/importar_productos.py scripts/demo/productos_ficticios.csv --grupos scripts/demo/grupos.json
python scripts/generar_embeddings.py

fastapi dev backend/app/main.py   # http://127.0.0.1:8000/docs
```

**3. Frontend.**

```bash
cd frontend
npm install
cp .env.example .env.local        # y completa los valores
npm run dev                       # http://localhost:5173
```

**Tests.**

```bash
pytest          # backend
ruff check .    # estilo de Python
cd frontend && npm run lint
```

## Estructura

```
backend/app/       API: routers/ (endpoints) y services/ (lógica)
backend/tests/     tests con pytest
frontend/src/      páginas (catálogo, /admin, /vitrina) y componentes
scripts/           importación, embeddings, evaluación y datos ficticios
db/migrations/     SQL numerado
docs/              requisitos del proyecto
```

Los requisitos completos están en [`docs/requisitos.md`](docs/requisitos.md).

## Licencia

[MIT](LICENSE)
