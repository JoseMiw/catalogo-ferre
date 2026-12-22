# CatalogoFerre

[![CI](https://github.com/JoseMiw/catalogo-ferre/actions/workflows/ci.yml/badge.svg)](https://github.com/JoseMiw/catalogo-ferre/actions/workflows/ci.yml)

En el mostrador de una ferretería, el cliente casi nunca pide las cosas como están en el sistema.
Dice "un tubo de tres cuartos" o "algo para destapar el desagüe", y en el sistema el producto se
llama "DESATORAD LIQ 1 LT". Encontrarlo depende de que el vendedor se lo sepa de memoria.

Hice este catálogo para eso: el vendedor escribe o dicta lo que pide el cliente y ve el producto
con su foto y su código. También tiene una vitrina que pasa productos en una TV de la tienda.

Hoy lo usa una ferretería en Lima con unos 3000 productos. Este repositorio es la versión pública,
con 200 productos inventados.

Demo: [catálogo](https://catalogo-ferre.vercel.app) · [vitrina](https://catalogo-ferre.vercel.app/vitrina)

> La API está en el plan gratis de Render y se duerme después de 15 minutos sin uso, así que la
> primera búsqueda puede tardar hasta un minuto. Después responde en menos de un segundo.

![Búsqueda por medida y por descripción](docs/img/busqueda.gif)

## Qué se puede buscar

Lo difícil no era mostrar productos, sino entender cómo se pide en el mostrador. Estas búsquedas
encuentran lo que deberían:

- `llave de paso tres cuartos`, `3/4`, `3/4"` o `¾`: las medidas se escriben de muchas formas.
- `pint latex bco`: abreviaturas, como vienen en los nombres del sistema.
- `martiyo`, `candao forte`: errores de tipeo.
- `011038` o `11038`: códigos, con o sin el cero adelante.
- `para proteger las manos`: descripciones. Encuentra guantes aunque el nombre no diga "manos".

También se puede dictar desde el celular, filtrar por grupo y marca, y abrir el detalle con la
foto grande.

Para el dueño hay un panel con login (`/admin`) donde importa los productos desde el Excel que
exporta su sistema, sube fotos desde el celular, carga los códigos de un segundo sistema y elige
qué pasa en la vitrina. Antes de importar, el panel muestra qué va a cambiar, sin guardar nada.

<p align="center">
  <img src="docs/img/vitrina.png" alt="Vitrina en la TV" width="49%">
  <img src="docs/img/admin.png" alt="Panel de administración" width="49%">
</p>

## Cómo funciona la búsqueda

Al principio pensé que con embeddings bastaba, pero el modelo no entendía medidas ni códigos.
La búsqueda por texto sí, aunque no servía para descripciones. Terminé combinando las dos, más
una tabla de usos:

```
lo que escribe o dicta el vendedor
      │
      ▼
normalizo medidas, abreviaturas y sinónimos
      │
      ├─► ¿es un código o nombra un producto ("tubo 3/4")?
      │        └─► búsqueda de texto (texto completo + pg_trgm)
      │
      └─► si no, es una descripción:
               1. tabla de usos: "destapar" → desatorador. Si coincide, van primero.
               2. embeddings: la consulta se convierte en un vector de 384 números
                  y se compara con los productos (pgvector).
               3. texto y embeddings se mezclan con Reciprocal Rank Fusion.
```

Los embeddings de los productos los calculo una vez, en mi PC, con
`scripts/generar_embeddings.py`. La API solo calcula el de la consulta.

## Resultados

Armé 30 consultas como las de un mostrador, 5 por categoría, cada una con el producto que debería
salir. Cuento un acierto si ese producto aparece entre los 5 primeros.

| Categoría | Ejemplo | Solo texto | Solo IA | Texto + IA | Texto + usos + IA |
|---|---|:-:|:-:|:-:|:-:|
| Medidas | `llave de paso tres cuartos` | 5/5 | 1/5 | 5/5 | 5/5 |
| Sinónimos y abreviaturas | `pegam p/ pvc` | 5/5 | 2/5 | 5/5 | 5/5 |
| Errores de tipeo | `tuvo pbc desague` | 5/5 | 2/5 | 5/5 | 5/5 |
| Códigos | `011038` | 5/5 | 0/5 | 5/5 | 5/5 |
| Marcas | `foco philips 9w` | 5/5 | 3/5 | 5/5 | 5/5 |
| Descripciones | `para proteger las manos` | 1/5 | 3/5 | 3/5 | 5/5 |
| Total | | 26/30 | 11/30 | 28/30 | 30/30 |

Ojo con el 30/30: las descripciones de la prueba también están en la tabla de usos, así que era
de esperar. Para una descripción que nadie anotó, lo realista es la columna "Texto + IA".

Se reproduce con `python scripts/evaluar_busqueda.py --modo hibrida`
(consultas en [`scripts/demo/consultas.json`](scripts/demo/consultas.json)).

En Render, una búsqueda tarda entre 0.2 y 0.4 s si es por texto, y cerca de 1 s si usa la IA.
La API ocupa unos 360 MB de los 512 MB del plan gratis.

## Problemas que tuve que resolver

**La API se caía por falta de memoria.** La primera versión usaba unos 680 MB con PyTorch y
Render la apagaba. Quité PyTorch, corrí el modelo directo con `onnxruntime` y `sentencepiece`, y
usé la versión cuantizada a 8 bits. Bajó a 360 MB y la búsqueda siguió acertando lo mismo.

**Las descripciones fallaban seguido.** El modelo es pequeño y los nombres vienen muy abreviados.
En vez de buscar un modelo más grande, que no cabía, agregué la tabla de usos. Es editable desde
la base de datos, sin tocar código, y la IA queda para lo que no está ahí.

**Dos sistemas sin un código en común.** La tienda usa dos programas y cada uno tiene sus
códigos. Escribí un script que cruza los productos por nombre, medidas y número de fábrica. Lo
que no es seguro no lo decide: lo separa para revisarlo a mano.

**No guardar lo que no se debe.** El Excel del negocio trae precios, costos, stock y proveedores.
El importador descarta esas columnas al leer, así que nunca llegan a la base.

Otras decisiones más chicas:

- No usé índice vectorial (HNSW). Con unos miles de productos, comparar con todos tarda
  milisegundos.
- No usé text-to-SQL. La búsqueda híbrida es más predecible y se puede medir.
- El login lo hace Supabase Auth. La API solo verifica el token (JWT) y no guarda contraseñas.
- El panel y la librería de login se cargan solo al entrar a `/admin`. Así el catálogo descarga
  272 KB en vez de 506 KB.

## Lo que no funciona tan bien

- Una descripción que no está en la tabla de usos puede traer resultados raros. "Algo para
  enroscar", por ejemplo, no trae nada útil.
- El modelo de IA es el que cabe en 512 MB. Con más memoria probaría uno más grande.
- La primera búsqueda después de un rato sin uso tarda, por el plan gratis de Render.
- Las fotos se suben una por una.

## Stack

| Parte | Tecnología |
|---|---|
| Frontend | React 19, Vite, Tailwind CSS 4 → Vercel |
| API | Python 3.14, FastAPI, psycopg 3 → Render |
| Base de datos | PostgreSQL en Supabase, con `pgvector` y `pg_trgm` |
| IA | `paraphrase-multilingual-MiniLM-L12-v2` (ONNX, 8 bits) |
| Imágenes | Pillow (WebP en dos tamaños) → Supabase Storage |
| Calidad | pytest (240 tests), ruff, oxlint, GitHub Actions |

## Correrlo en local

Necesitas Python 3.14, Node.js 24 y un proyecto gratis de [Supabase](https://supabase.com).

1. En el SQL Editor de Supabase, ejecuta en orden los archivos de
   [`db/migrations/`](db/migrations/) (`001` a `007`).

2. API:

   ```bash
   python -m venv .venv
   .venv\Scripts\activate            # Linux/Mac: source .venv/bin/activate
   python -m pip install -r requirements-dev.txt
   cp .env.example .env              # completa los valores

   python scripts/descargar_modelo.py
   python scripts/importar_productos.py scripts/demo/productos_ficticios.csv --grupos scripts/demo/grupos.json
   python scripts/generar_embeddings.py

   fastapi dev backend/app/main.py   # http://127.0.0.1:8000/docs
   ```

3. Frontend:

   ```bash
   cd frontend
   npm install
   cp .env.example .env.local        # completa los valores
   npm run dev                       # http://localhost:5173
   ```

Tests: `pytest` y `ruff check .` en la raíz, y `npm run lint` en `frontend/`.

## Estructura

```
backend/app/       API: routers/ (endpoints) y services/ (lógica)
backend/tests/     tests
frontend/src/      catálogo, /admin y /vitrina
scripts/           importación, embeddings, evaluación y datos ficticios
db/migrations/     SQL numerado
docs/              requisitos
```

Los requisitos completos están en [`docs/requisitos.md`](docs/requisitos.md).

## Licencia

[MIT](LICENSE)
