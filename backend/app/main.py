"""API de CatalogoFerre.

Arrancar en local:  fastapi dev backend/app/main.py
Documentación:      http://127.0.0.1:8000/docs
"""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db import abrir_pool, cerrar_pool
from app.routers import admin, busqueda, catalogo, vitrina
from app.services.embeddings import precargar_modelo

# En local lee el .env (DATABASE_URL). En Render las variables ya existen y no
# hay .env, así que no hace nada.
load_dotenv()

# Si no se define CORS_ORIGENES, solo se permite el frontend en local (Vite).
ORIGENES_POR_DEFECTO = "http://localhost:5173"


def leer_origenes_cors() -> list[str]:
    """Sitios que pueden llamar a la API desde el navegador.

    CORS_ORIGENES="http://localhost:5173, https://x.vercel.app"
    -> ["http://localhost:5173", "https://x.vercel.app"]
    """
    texto = os.environ.get("CORS_ORIGENES", ORIGENES_POR_DEFECTO)
    return [origen.strip() for origen in texto.split(",") if origen.strip()]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Lo de antes del yield corre al encender la API; lo de después, al apagarla.

    Al arrancar: carga el modelo de IA (para que la primera búsqueda no sea
    lenta) y abre el pool de conexiones. Al apagar: cierra el pool.
    """
    precargar_modelo()
    abrir_pool()
    yield
    cerrar_pool()


app = FastAPI(title="CatalogoFerre API", lifespan=lifespan)
# CORS: el navegador solo deja que el frontend (otro sitio) lea las respuestas
# de la API si la API dice que ese sitio está permitido. Un middleware revisa
# todas las peticiones antes de que lleguen a los endpoints.
app.add_middleware(
    CORSMiddleware,
    allow_origins=leer_origenes_cors(),
    allow_methods=["GET", "POST", "PUT"],  # POST/PUT: cambios desde /admin
    # Authorization: el token del admin. Content-Type: para mandar JSON (vitrina).
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(busqueda.router)
app.include_router(catalogo.router)
app.include_router(admin.router)
app.include_router(vitrina.router)


@app.get("/salud")
def salud() -> dict[str, str]:
    """Responde si la API está encendida."""
    return {"estado": "ok"}
