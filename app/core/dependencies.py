"""dependencies.py — de donde sale el usuario de cada peticion.

API.md es explicito: **ninguna ruta lleva el id del usuario**, se deduce del
token. Esta dependencia es el unico sitio que lo resuelve, y devuelve un
ObjectId que los servicios meten en cada filtro. Mientras nadie salte esta
capa, no existe la ruta por la que un usuario lea datos de otro.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import Depends, Request

from app.core.config import config
from app.core.exceptions import NoAutorizado
from app.core.security import leer_token
from app.repositories import sesion_repository


@dataclass(frozen=True)
class Actor:
    """Quien hace la peticion, ya verificado."""

    id: ObjectId
    jti: str
    expira: datetime


def _token_de(request: Request) -> str:
    """Lee el token del Authorization o de la cookie, en ese orden.

    Los dos esquemas conviven porque el frontend soporta los dos
    (VITE_AUTH_COOKIES). Aceptar ambos aqui evita tener dos juegos de rutas.
    """
    cabecera = request.headers.get("Authorization", "")
    if cabecera.startswith("Bearer "):
        token = cabecera[7:].strip()
        if token:
            return token

    if config.auth_cookies:
        cookie = request.cookies.get(config.cookie_name)
        if cookie:
            return cookie

    raise NoAutorizado("Necesitas entrar para ver esto.")


async def usuario_actual(request: Request) -> Actor:
    contenido = leer_token(_token_de(request))

    # El token puede ser criptograficamente valido y aun asi estar muerto: el
    # usuario cerro sesion. Sin esta comprobacion, "Salir" no significaria nada
    # hasta que el token expirara por su cuenta, treinta dias despues.
    jti = contenido["jti"]
    if await sesion_repository.esta_revocado(jti):
        raise NoAutorizado()

    try:
        usuario_id = ObjectId(contenido["sub"])
    except (InvalidId, TypeError) as e:
        raise NoAutorizado() from e

    return Actor(
        id=usuario_id,
        jti=jti,
        expira=datetime.fromtimestamp(contenido["exp"], tz=UTC),
    )


UsuarioActual = Annotated[Actor, Depends(usuario_actual)]
