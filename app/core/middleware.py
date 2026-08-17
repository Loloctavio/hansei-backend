"""middleware.py — el orden en que se instalan.

Starlette ejecuta los middlewares en orden inverso al de registro: el ultimo
que se agrega es el primero que ve la peticion. Por eso se registran de dentro
hacia fuera, y el orden de este archivo se lee al reves:

    peticion -> CORS -> RequestId -> Seguridad -> Tamano -> RateLimit -> rutas

- CORS va el primero de todos porque tiene que contestar el preflight OPTIONS
  aunque todo lo demas rechace la peticion. Si el rate limit se pusiera por
  delante, un 429 sin cabeceras CORS le llega al navegador como un error de red
  y el usuario ve "no se pudo conectar" en vez del mensaje real.
- RequestId va antes que nada que loguee, para que todas las lineas de una
  peticion compartan el id.
- El limite de tamano va antes del rate limit para no gastar cuota en algo que
  se va a rechazar de todos modos.
"""

from fastapi import FastAPI

from app.middlewares import cors_middleware
from app.middlewares.auth_middleware import SeguridadMiddleware
from app.middlewares.logging_middleware import LoggingMiddleware
from app.middlewares.rate_limit_middleware import RateLimitMiddleware, TamanoMaximoMiddleware
from app.middlewares.request_id_middleware import RequestIdMiddleware


def instalar(app: FastAPI) -> None:
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(TamanoMaximoMiddleware)
    app.add_middleware(SeguridadMiddleware)
    app.add_middleware(LoggingMiddleware)
    app.add_middleware(RequestIdMiddleware)
    cors_middleware.instalar(app)
