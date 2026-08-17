"""request_id_middleware.py — un identificador por peticion.

Sirve para lo unico que importa cuando algo falla en produccion: poder pegar
el id que vio el usuario en el buscador de logs y ver esa peticion completa.
Se respeta el id que venga de un proxy para no romper la traza.
"""

import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.logging import id_peticion

CABECERA = "X-Request-ID"


class RequestIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        recibido = request.headers.get(CABECERA, "").strip()
        # Se recorta: un proxy hostil podria mandar una cabecera de megabytes y
        # esto va a parar a todas las lineas de log de la peticion.
        identificador = recibido[:64] if recibido else uuid.uuid4().hex[:16]

        token = id_peticion.set(identificador)
        request.state.request_id = identificador
        try:
            respuesta = await call_next(request)
        finally:
            id_peticion.reset(token)

        respuesta.headers[CABECERA] = identificador
        return respuesta
