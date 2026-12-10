"""API de CatalogoFerre.

Arrancar en local:  fastapi dev backend/app/main.py
Documentación:      http://127.0.0.1:8000/docs
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI

from app.db import abrir_pool, cerrar_pool
from app.routers import busqueda, catalogo
from app.services.embeddings import precargar_modelo

# En local lee el .env (DATABASE_URL). En Render las variables ya existen y no
# hay .env, así que no hace nada.
load_dotenv()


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
app.include_router(busqueda.router)
app.include_router(catalogo.router)


@app.get("/salud")
def salud() -> dict[str, str]:
    """Responde si la API está encendida."""
    return {"estado": "ok"}
