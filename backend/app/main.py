"""API de CatalogoFerre.

Arrancar en local:  fastapi dev backend/app/main.py
Documentación:      http://127.0.0.1:8000/docs
"""

from dotenv import load_dotenv
from fastapi import FastAPI

from app.routers import busqueda, catalogo

# En local lee el .env (DATABASE_URL). En Render las variables ya existen y no
# hay .env, así que no hace nada.
load_dotenv()

app = FastAPI(title="CatalogoFerre API")
app.include_router(busqueda.router)
app.include_router(catalogo.router)


@app.get("/salud")
def salud() -> dict[str, str]:
    """Responde si la API está encendida."""
    return {"estado": "ok"}
