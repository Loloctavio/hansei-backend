"""rate_limit_middleware.py — limites de peticiones y de tamano.

El contador vive en memoria del proceso. Es honesto decir lo que eso implica:
con varias replicas en Railway cada una lleva su propia cuenta, asi que el
limite real es N veces el configurado. Para frenar fuerza bruta contra
/auth/acceso alcanza; si algun dia hace falta un limite exacto, el reemplazo es
Redis y solo cambia este archivo.
"""

import time
from collections import defaultdict, deque

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import config
from app.core.exceptions import DemasiadasPeticiones, PayloadDemasiadoGrande

RUTAS_SENSIBLES = ("/auth/acceso", "/auth/registro")


def _cliente(request: Request) -> str:
    """La IP del cliente.

    Railway pone X-Forwarded-For; se toma el primer valor, que es el cliente
    original. Es falsificable si alguien llega al backend sin pasar por el
    proxy, asi que esto sirve para frenar abuso accidental o de fuerza bruta
    simple, no para una lista negra.
    """
    reenviado = request.headers.get("X-Forwarded-For", "")
    if reenviado:
        return reenviado.split(",")[0].strip()
    return request.client.host if request.client else "desconocido"


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Ventana deslizante por IP.

    Se usa un deque de marcas de tiempo en vez de un contador con reinicio por
    minuto: con el contador, alguien puede gastar el limite entero al final de
    una ventana y otra vez al principio de la siguiente, y pasar el doble en un
    instante.
    """

    def __init__(self, app) -> None:
        super().__init__(app)
        self._general: dict[str, deque[float]] = defaultdict(deque)
        self._sensibles: dict[str, deque[float]] = defaultdict(deque)
        self._ultima_limpieza = time.monotonic()

    def _permitir(
        self, registro: dict[str, deque[float]], clave: str, maximo: int, ventana: int
    ) -> bool:
        ahora = time.monotonic()
        marcas = registro[clave]
        while marcas and ahora - marcas[0] > ventana:
            marcas.popleft()
        if len(marcas) >= maximo:
            return False
        marcas.append(ahora)
        return True

    def _limpiar(self) -> None:
        """Tira las IPs que ya no tienen marcas vivas.

        Sin esto, el diccionario crece con una entrada por IP que haya pasado
        alguna vez y el proceso se queda sin memoria a base de escaneos.
        """
        ahora = time.monotonic()
        if ahora - self._ultima_limpieza < 300:
            return
        self._ultima_limpieza = ahora
        for registro, ventana in (
            (self._general, config.rate_limit_window_sec),
            (self._sensibles, config.rate_limit_auth_window_sec),
        ):
            for clave in [k for k, v in registro.items() if not v or ahora - v[-1] > ventana]:
                del registro[clave]

    async def dispatch(self, request: Request, call_next) -> Response:
        if not config.rate_limit_enabled or request.url.path.startswith("/health"):
            return await call_next(request)

        self._limpiar()
        clave = _cliente(request)

        if request.url.path in RUTAS_SENSIBLES and request.method == "POST":
            permitido = self._permitir(
                self._sensibles,
                clave,
                config.rate_limit_auth_requests,
                config.rate_limit_auth_window_sec,
            )
            if not permitido:
                error = DemasiadasPeticiones(
                    "Demasiados intentos de acceso. Espera un minuto y vuelve a probar."
                )
                return JSONResponse(status_code=error.status_code, content=error.cuerpo())

        if not self._permitir(
            self._general, clave, config.rate_limit_requests, config.rate_limit_window_sec
        ):
            error = DemasiadasPeticiones()
            return JSONResponse(status_code=error.status_code, content=error.cuerpo())

        return await call_next(request)


class TamanoMaximoMiddleware(BaseHTTPMiddleware):
    """Corta los cuerpos demasiado grandes antes de leerlos.

    Vive aqui porque es el mismo tipo de defensa que el rate limit. Importa
    sobre todo por PUT /datos, que acepta el historial completo: sin este
    limite, un archivo de 500 MB se lee entero en memoria antes de que pydantic
    tenga ocasion de rechazarlo.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        declarado = request.headers.get("content-length")
        if declarado and declarado.isdigit() and int(declarado) > config.max_request_bytes:
            mb = config.max_request_bytes / 1_048_576
            error = PayloadDemasiadoGrande(f"El archivo pesa demasiado. El maximo es {mb:.0f} MB.")
            return JSONResponse(status_code=error.status_code, content=error.cuerpo())
        return await call_next(request)
