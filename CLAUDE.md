# CatalogoFerre

Catálogo de productos con búsqueda inteligente para el mostrador de una ferretería en Lima, Perú.
El vendedor escribe o dicta lo que pide el cliente ("tubo de 3/4", "algo para destapar desagüe")
y ve tarjetas con **imagen, código y nombre**. Incluye una vitrina en TV que pasa productos en bucle.

Proyecto de portafolio en GitHub (repo público, datos ficticios) y herramienta real
(despliegue privado aparte, con datos reales). Requerimientos completos: `docs/requisitos.md`.

## Sobre mí y cómo quiero trabajar

- Soy estudiante de Ingeniería de Sistemas. Sé PostgreSQL, React y Tailwind.
  **Es mi primer proyecto en Python/FastAPI y mi primera vez con IA/embeddings.**
- Quiero entender y poder defender en una entrevista todo lo que se escribe.

Reglas de trabajo (obligatorias):

1. **Una tarea a la vez.** Antes de escribir código, explica en pocas líneas qué vas a hacer,
   qué archivos vas a crear o tocar y por qué. **Espera mi OK** antes de hacerlo.
2. **No avances a la siguiente tarea** sin que yo lo pida, aunque parezca obvia.
3. Explica Python a nivel principiante: qué hace cada librería nueva, decoradores,
   type hints, entornos virtuales, etc. Explicaciones cortas, en español.
4. Cambios pequeños y revisables. Nada de generar muchos archivos de golpe.
5. Al terminar cada paso, propón un mensaje de commit. Yo hago el commit.
6. Si algo de este archivo choca con lo que te pido, pregúntame.

## Stack

| Parte | Tecnología |
|---|---|
| Backend | Python 3.14 + FastAPI |
| Base de datos | PostgreSQL en Supabase, con `pgvector` y `pg_trgm` |
| IA | Embeddings multilingües (384 dimensiones) con `onnxruntime` + `sentencepiece`, sin PyTorch ni `fastembed` (para caber en 512 MB) |
| Frontend | React + Tailwind, mobile-first (Node.js 24) |
| Imágenes | Supabase Storage, WebP en dos tamaños (miniatura y grande) |
| Deploy | Vercel (frontend), Render (API) |
| CI | GitHub Actions |

## Estructura

```
backend/app/        API FastAPI (main.py, routers/, services/, db.py)
backend/tests/      tests con pytest
frontend/           React + Tailwind
scripts/            se corren en local: datos ficticios, importación, embeddings
db/migrations/      SQL numerado (001_..., 002_...)
docs/               requisitos y documentación
data/               ARCHIVOS REALES — en .gitignore, nunca se suben
```

## Reglas de datos (no negociables)

- **Nunca guardar ni mostrar:** precio, costo, stock, proveedor (RYF, LSRO, BRP), cantidades
  vendidas ni importes. El importador descarta esas columnas al leer.
- **Nunca leer, copiar ni hacer commit de nada en `data/`.** Ahí está el Excel real del negocio.
- **Nunca escribir claves en el código.** Todo va en `.env` (en .gitignore); en el repo solo `.env.example`.
- El repo público usa ~200 productos **ficticios** generados por `scripts/`.
- No usar el nombre real del negocio en el código ni en el README.

## Decisiones de diseño ya tomadas

- 4 tablas: `grupo`, `marca`, `producto`, `sinonimo`. Ver `docs/requisitos.md`.
- `producto.codigo_taqini` es la clave para re-importar (upsert). Se muestra
  `COALESCE(codigo_sayge, codigo_taqini)`.
- Los códigos se leen **siempre como texto** (hay códigos con ceros a la izquierda).
- Búsqueda híbrida: texto normalizado (medidas, abreviaturas, sinónimos, pg_trgm)
  + semántica (embeddings), combinadas con Reciprocal Rank Fusion. No text-to-SQL.
- Los embeddings de productos se calculan con un script local, **no en Render**.
  La API solo vectoriza la consulta.
- Sin índice vectorial (HNSW): con ~5,000 productos no hace falta.
- Extensiones y tablas se crean con archivos SQL en `db/migrations/`, no con clics en Supabase.

## Convenciones

- Python: nombres en español para el dominio (`producto`, `normalizar_medidas`),
  type hints en todas las funciones, formato con `ruff`.
- Tests con `pytest`. Toda función de normalización tiene tests con ejemplos reales
  de nombres de ferretería.
- Commits pequeños, en español, estilo Conventional Commits:
  `feat: importador de productos`, `test: casos de medidas en pulgadas`, `docs: ...`.
