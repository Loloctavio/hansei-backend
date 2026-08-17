"""cors_middleware.py — quien puede llamar a esta API desde un navegador.

API.md lo fija: en desarrollo el frontend corre en http://localhost:5173 y hay
que permitir GET, POST, PATCH, PUT, DELETE, OPTIONS con Authorization y
Content-Type.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import config
from app.core.logging import obtener_logger
from app.middlewares.request_id_middleware import CABECERA

logger = obtener_logger(__name__)


def instalar(app: FastAPI) -> None:
    origenes = config.origenes_cors

    if not origenes:
        logger.warning("CORS sin origenes: el navegador rechazara toda llamada del frontend")

    # Con cookies httpOnly no se puede usar '*': el navegador exige un origen
    # explicito cuando la peticion lleva credenciales. Por eso los origenes se
    # listan siempre, tambien en el modo de token.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origenes,
        allow_credentials=config.auth_cookies,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Accept", CABECERA],
        expose_headers=[CABECERA],
        max_age=600,
    )
