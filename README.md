# CatalogoFerre

[![CI](https://github.com/JoseMiw/catalogo-ferre/actions/workflows/ci.yml/badge.svg)](https://github.com/JoseMiw/catalogo-ferre/actions/workflows/ci.yml)

Catálogo de productos para el mostrador de una ferretería. El vendedor escribe o dicta lo que pide
el cliente, por ejemplo "tubo de 3/4" o "algo para destapar el desagüe", y ve los productos que
coinciden, con su foto, código y nombre. También tiene una vitrina que pasa productos en bucle en
una TV de la tienda, y un panel donde el dueño carga los productos y las fotos.

Demo: [catálogo](https://catalogo-ferre.vercel.app) · [vitrina](https://catalogo-ferre.vercel.app/vitrina)
(la primera búsqueda puede tardar hasta un minuto, porque la API gratuita se duerme sin uso).

![Búsqueda por medida y por descripción](docs/img/busqueda.gif)

## Por qué lo hice

En el mostrador, el cliente casi nunca pide las cosas como están en el sistema. Pide "algo para
destapar el desagüe", y en el sistema el producto se llama "DESATORAD LIQ 1 LT". Encontrarlo depende de que el
vendedor se lo sepa de memoria.

Hoy lo usa una ferretería en Lima con unos 3000 productos. Este repositorio es la versión pública,
con 200 productos inventados.

## Qué hace

Busca los productos aunque se escriban de distintas formas:

- Medidas: `3/4`, `tres cuartos`, `3/4"` y `¾` son lo mismo.
- Abreviaturas, como vienen en los nombres: `pint latex bco` encuentra "Pintura látex blanco".
- Errores de tipeo: `martiyo`, `candao forte`.
- Códigos, con o sin el cero adelante: `011038` o `11038`.
- Descripciones: `para proteger las manos` encuentra guantes, aunque el nombre no diga "manos".

Además se puede dictar desde el celular, filtrar por grupo y marca, y abrir cada producto con su
foto grande.

En el panel de administración (`/admin`, con login) el dueño importa los productos desde el Excel
que exporta su sistema, sube fotos desde el celular, carga los códigos de un segundo sistema y
elige qué productos pasan en la vitrina. Antes de importar, el panel muestra qué va a cambiar, sin
guardar nada.

<p align="center">
  <img src="docs/img/vitrina.png" alt="Vitrina en la TV" width="49%">
  <img src="docs/img/admin.png" alt="Panel de administración" width="49%">
</p>

## Cómo funciona la búsqueda

Al principio pensé que con embeddings bastaba, pero el modelo no entendía medidas ni códigos. La
búsqueda por texto sí, aunque no servía para descripciones. Terminé combinando las dos, más una
tabla de usos. Cuando llega una búsqueda:

1. Normalizo el texto: medidas, abreviaturas y sinónimos.
2. Si es un código o nombra un producto ("tubo 3/4"), uso la búsqueda de texto de PostgreSQL
   (texto completo más `pg_trgm` para los errores de tipeo).
3. Si es una descripción, primero miro la tabla de usos ("destapar" → desatorador). Si coincide,
   esos productos van primero.
4. Después busco con embeddings: la consulta se convierte en un vector de 384 números y se compara
   con los de los productos (`pgvector`). Ese resultado se mezcla con el de texto usando Reciprocal
   Rank Fusion.

Los embeddings de los productos los calculo una vez, en mi PC, con `scripts/generar_embeddings.py`.
La API solo calcula el de la consulta.

## Resultados

Armé 30 consultas como las de un mostrador (medidas, abreviaturas, errores de tipeo, códigos,
marcas y descripciones), cada una con el producto que debería salir. Cuento un acierto si ese
producto aparece entre los 5 primeros.

Solo con texto acierta 26 de 30, y falla en las descripciones. Solo con IA acierta 11, porque no
entiende medidas ni códigos. Juntos llegan a 28, y con la tabla de usos a 30.

Ojo con ese 30: las descripciones de la prueba también están en la tabla de usos, así que era de
esperar. Para una descripción que nadie anotó, lo realista es el 28.

Se reproduce con `python scripts/evaluar_busqueda.py --modo hibrida`. Las consultas están en
[`scripts/demo/consultas.json`](scripts/demo/consultas.json).

En Render, una búsqueda tarda entre 0.2 y 0.4 segundos si es por texto, y cerca de 1 segundo si
usa la IA.

## Problemas que tuve que resolver

**La API se caía por falta de memoria.** La primera versión usaba unos 680 MB con PyTorch, y el
plan gratis de Render da 512. Quité PyTorch, corrí el modelo directo con `onnxruntime` y
`sentencepiece`, y usé la versión cuantizada a 8 bits. Bajó a 360 MB y la búsqueda siguió
acertando lo mismo.

**Las descripciones fallaban seguido.** El modelo es pequeño y los nombres vienen muy abreviados.
En vez de buscar un modelo más grande, que no cabía, agregué la tabla de usos. Se edita en la base
de datos, sin tocar código, y la IA queda para lo que no está ahí.

**Dos sistemas sin un código en común.** La tienda usa dos programas y cada uno tiene sus códigos.
Escribí un script que cruza los productos por nombre, medidas y número de fábrica. Lo que no es
seguro no lo decide: lo separa para revisarlo a mano.

**No guardar lo que no se debe.** El Excel del negocio trae precios, costos, stock y proveedores.
El importador descarta esas columnas al leer, así que nunca llegan a la base.

Otras decisiones más chicas: no usé índice vectorial, porque con unos miles de productos comparar
con todos tarda milisegundos. Tampoco text-to-SQL, porque la búsqueda híbrida es más predecible y
se puede medir. El login lo hace Supabase Auth y la API solo verifica el token, sin guardar
contraseñas. Y el panel se carga solo al entrar a `/admin`, así el catálogo descarga 272 KB en vez
de 506.

## Lo que no funciona tan bien

- Una descripción que no está en la tabla de usos puede traer resultados raros. "Algo para
  enroscar", por ejemplo, no trae nada útil.
- El modelo de IA es el que cabe en 512 MB. Con más memoria probaría uno más grande.
- La primera búsqueda después de un rato sin uso tarda, por el plan gratis de Render.
- Las fotos se suben una por una.

## Tecnologías

- Frontend: React 19, Vite y Tailwind CSS 4, publicado en Vercel.
- API: Python 3.14, FastAPI y psycopg 3, publicada en Render.
- Base de datos: PostgreSQL en Supabase, con `pgvector` y `pg_trgm`.
- IA: `paraphrase-multilingual-MiniLM-L12-v2` en ONNX, cuantizado a 8 bits.
- Imágenes: Pillow (WebP en dos tamaños) y Supabase Storage.
- Calidad: 240 tests con pytest, ruff, oxlint y GitHub Actions.

## Correrlo en local

Necesitas Python 3.14, Node.js 24 y un proyecto gratis de [Supabase](https://supabase.com).

Primero, en el SQL Editor de Supabase, ejecuta en orden los archivos de
[`db/migrations/`](db/migrations/), del `001` al `007`.

Después la API:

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

Y el frontend:

```bash
cd frontend
npm install
cp .env.example .env.local        # completa los valores
npm run dev                       # http://localhost:5173
```

Los tests se corren con `pytest` y `ruff check .` en la raíz, y `npm run lint` en `frontend/`.

## Estructura

- `backend/app/`: la API, con `routers/` (endpoints) y `services/` (lógica).
- `backend/tests/`: los tests.
- `frontend/src/`: el catálogo, `/admin` y `/vitrina`.
- `scripts/`: importación, embeddings, evaluación y datos ficticios.
- `db/migrations/`: el SQL numerado.
- `docs/`: los [requisitos completos](docs/requisitos.md).

## Licencia

[MIT](LICENSE)
