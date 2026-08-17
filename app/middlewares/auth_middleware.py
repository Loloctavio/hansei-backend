"""auth_middleware.py — cabeceras de seguridad.

La autenticacion en si **no** es un middleware: vive en
`core/dependencies.usuario_actual`, como dependencia de cada ruta protegida.
Es a proposito. Un middleware que autentica tiene que llevar una lista de
rutas publicas, y esa lista se desactualiza en cuanto alguien agrega un
endpoint sin acordarse de ella; con dependencias, una ruta nueva nace privada
si declara `UsuarioActual` y publica si no, sin listas que mantener.

Lo que si es transversal son estas cabeceras.
"""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import config

CABECERAS = {
    # La API solo devuelve JSON; sin esto un navegador puede intentar adivinar
    # el tipo y ejecutar como HTML algo que guardo un usuario.
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    # Ninguna respuesta de esta API deberia acabar en una cache compartida:
    # todas son datos privados de un usuario.
    "Cache-Control": "no-store",
}


class SeguridadMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        respuesta = await call_next(request)
        for clave, valor in CABECERAS.items():
            respuesta.headers.setdefault(clave, valor)

        # HSTS solo en produccion: en local se sirve por http y esta cabecera
        # dejaria el navegador convencido de que localhost es https durante
        # meses, rompiendo cualquier otro proyecto en el mismo puerto.
        if config.es_produccion:
            respuesta.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return respuesta
