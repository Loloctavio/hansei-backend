"""logging_middleware.py — una linea por peticion.

No se registra el cuerpo. Por /auth/acceso pasan contrasenas en claro y por
/datos pasa la bitacora entera del usuario: nada de eso tiene por que quedar
escrito en un agregador de logs.
"""

import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.logging import obtener_logger

logger = obtener_logger("app.acceso")

# El health check de Railway pega cada pocos segundos. Registrarlo entierra
# todo lo demas.
RUTAS_SILENCIOSAS = {"/health", "/health/listo"}


class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        inicio = time.perf_counter()
        respuesta = await call_next(request)
        ms = (time.perf_counter() - inicio) * 1000

        if request.url.path in RUTAS_SILENCIOSAS and respuesta.status_code < 400:
            return respuesta

        logger.info(
            "%s %s %s %.1fms",
            request.method,
            request.url.path,
            respuesta.status_code,
            ms,
            extra={
                "metodo": request.method,
                "ruta": request.url.path,
                "status": respuesta.status_code,
                "ms": round(ms, 1),
            },
        )
        return respuesta
