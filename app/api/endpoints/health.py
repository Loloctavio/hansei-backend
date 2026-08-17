"""health.py — /health y /health/listo.

Dos rutas porque responden preguntas distintas:

- `/health` dice si el proceso vive. Nunca consulta Mongo. Si devolviera 503
  porque la base esta caida, Railway reiniciaria el contenedor una y otra vez
  sin arreglar nada.
- `/health/listo` dice si ademas puede atender: ahi si se comprueba la base.
"""

from fastapi import APIRouter, Response, status

from app.core.config import config
from app.db.mongodb import esta_viva

router = APIRouter(tags=["salud"])


@router.get("/health", summary="El proceso responde")
async def salud():
    return {"estado": "ok", "app": config.app_name, "entorno": config.app_env}


@router.get("/health/listo", summary="El proceso puede atender peticiones")
async def listo(respuesta: Response):
    mongo = await esta_viva()
    if not mongo:
        respuesta.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {"estado": "ok" if mongo else "degradado", "mongo": mongo}
