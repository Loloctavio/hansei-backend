"""exceptions.py — el formato de error que espera el frontend.

`src/datos/cliente.ts` lee `error.mensaje`, `error.codigo` y `error.campos` y
pinta el mensaje tal cual al usuario. Por eso todo lo que sale de aqui va en
espanol y es accionable: no hay una capa de traduccion del otro lado.

    { "error": { "codigo": "...", "mensaje": "...", "campos": { ... } } }
"""

from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logging import obtener_logger

logger = obtener_logger(__name__)


class ErrorApi(Exception):
    """Error de negocio con todo lo que la interfaz necesita para reaccionar."""

    def __init__(
        self,
        status_code: int,
        codigo: str,
        mensaje: str,
        campos: dict[str, str] | None = None,
    ) -> None:
        super().__init__(mensaje)
        self.status_code = status_code
        self.codigo = codigo
        self.mensaje = mensaje
        self.campos = campos

    def cuerpo(self) -> dict[str, Any]:
        error: dict[str, Any] = {"codigo": self.codigo, "mensaje": self.mensaje}
        if self.campos:
            error["campos"] = self.campos
        return {"error": error}


# ---------- los errores concretos que usa la app ----------


class NoAutorizado(ErrorApi):
    def __init__(self, mensaje: str = "Tu sesion expiro. Vuelve a entrar.") -> None:
        super().__init__(status.HTTP_401_UNAUTHORIZED, "no_autorizado", mensaje)


class CredencialesInvalidas(ErrorApi):
    """Mismo mensaje para correo inexistente y contrasena mala, a proposito:
    distinguirlos le regala al atacante una lista de correos registrados."""

    def __init__(self) -> None:
        super().__init__(
            status.HTTP_401_UNAUTHORIZED,
            "credenciales_invalidas",
            "Correo o contrasena incorrectos.",
        )


class CorreoRegistrado(ErrorApi):
    def __init__(self) -> None:
        super().__init__(
            status.HTTP_409_CONFLICT,
            "correo_registrado",
            "Ese correo ya tiene una cuenta.",
            {"email": "Este correo ya esta registrado."},
        )


class NoEncontrado(ErrorApi):
    def __init__(self, mensaje: str = "Eso ya no existe.") -> None:
        super().__init__(status.HTTP_404_NOT_FOUND, "no_encontrado", mensaje)


class DatosInvalidos(ErrorApi):
    def __init__(self, mensaje: str, campos: dict[str, str] | None = None) -> None:
        super().__init__(status.HTTP_400_BAD_REQUEST, "datos_invalidos", mensaje, campos)


class DemasiadasPeticiones(ErrorApi):
    def __init__(self, mensaje: str = "Demasiados intentos. Espera un momento.") -> None:
        super().__init__(status.HTTP_429_TOO_MANY_REQUESTS, "demasiadas_peticiones", mensaje)


class PayloadDemasiadoGrande(ErrorApi):
    def __init__(self, mensaje: str = "El archivo es demasiado grande.") -> None:
        super().__init__(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "payload_grande", mensaje)


# ---------- traduccion de errores ajenos al mismo formato ----------

_POR_STATUS = {
    400: ("datos_invalidos", "Los datos enviados no son validos."),
    401: ("no_autorizado", "Tu sesion expiro. Vuelve a entrar."),
    403: ("prohibido", "No tienes permiso para hacer eso."),
    404: ("no_encontrado", "Eso ya no existe."),
    405: ("metodo_no_permitido", "Esa operacion no esta disponible aqui."),
    409: ("conflicto", "Ese registro ya existe."),
    413: ("payload_grande", "El archivo es demasiado grande."),
    429: ("demasiadas_peticiones", "Demasiados intentos. Espera un momento."),
}

_CAMPOS_LEGIBLES = {
    "nombre": "nombre",
    "email": "correo",
    "password": "contrasena",
    "categoria": "categoria",
    "frecuencia": "frecuencia",
    "pasoMinimo": "paso minimo",
    "mejora": "mejora",
    "obstaculo": "obstaculo",
    "hecho": "hecho",
}


def _campos_de_pydantic(exc: RequestValidationError) -> dict[str, str]:
    """Convierte los errores de pydantic en el mapa `campos` de API.md.

    Los mensajes de pydantic vienen en ingles y hablan de tipos; aqui se
    reescriben para que se puedan pintar junto al input sin avergonzar a nadie.
    """
    campos: dict[str, str] = {}
    for error in exc.errors():
        ruta = [str(p) for p in error["loc"] if p not in ("body", "query", "path")]
        if not ruta:
            continue
        campo = ruta[-1]
        legible = _CAMPOS_LEGIBLES.get(campo, campo)
        tipo = error.get("type", "")
        if tipo == "missing":
            campos[campo] = f"Falta {legible}."
        elif "enum" in tipo or "literal" in tipo:
            campos[campo] = f"Ese valor de {legible} no es valido."
        else:
            campos[campo] = f"Revisa el campo {legible}."
    return campos


def registrar_manejadores(app: FastAPI) -> None:
    """Engancha los tres manejadores para que ninguna respuesta >= 400 se
    escape del formato de API.md."""

    @app.exception_handler(ErrorApi)
    async def _error_api(_: Request, exc: ErrorApi) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content=exc.cuerpo())

    @app.exception_handler(RequestValidationError)
    async def _validacion(_: Request, exc: RequestValidationError) -> JSONResponse:
        campos = _campos_de_pydantic(exc)
        error = DatosInvalidos("Revisa los datos del formulario.", campos or None)
        return JSONResponse(status_code=error.status_code, content=error.cuerpo())

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        codigo, mensaje = _POR_STATUS.get(
            exc.status_code, ("error", "La peticion no se pudo completar.")
        )
        if isinstance(exc.detail, str) and exc.detail and exc.status_code not in _POR_STATUS:
            mensaje = exc.detail
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"codigo": codigo, "mensaje": mensaje}},
        )

    @app.exception_handler(Exception)
    async def _no_previsto(request: Request, exc: Exception) -> JSONResponse:
        # El detalle va al log, nunca al cliente: los stack traces filtran
        # rutas, versiones y a veces cadenas de conexion.
        logger.exception(
            "error no controlado",
            extra={"ruta": request.url.path, "metodo": request.method, "error": str(exc)},
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "codigo": "error_interno",
                    "mensaje": "El servidor tuvo un problema. Intenta de nuevo.",
                }
            },
        )
