"""API de CatalogoFerre.

Arrancar en local:  fastapi dev backend/app/main.py
Documentación:      http://127.0.0.1:8000/docs
"""

from fastapi import FastAPI

app = FastAPI(title="CatalogoFerre API")


@app.get("/salud")
def salud() -> dict[str, str]:
    """Responde si la API está encendida."""
    return {"estado": "ok"}
