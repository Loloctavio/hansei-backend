"""auth_controller.py — orquesta el caso de uso de sesion.

El servicio decide si alguien entra; el controlador traduce esa decision a una
respuesta HTTP y, si toca, a una cookie. Los endpoints no saben de cookies.
"""

from typing import Any

from fastapi import Response

from app.core.config import config
from app.core.dependencies import Actor
from app.core.security import TokenEmitido
from app.services import auth_service


def _poner_cookie(respuesta: Response, emitido: TokenEmitido) -> None:
    """Deja la sesion en una cookie httpOnly.

    httponly la esconde de cualquier JavaScript, que es lo que la hace
    resistente a XSS; secure y samesite son las dos que evitan que viaje en
    claro o en peticiones de otro sitio. En produccion las tres tienen que
    estar puestas o la cookie es peor que el token.
    """
    respuesta.set_cookie(
        key=config.cookie_name,
        value=emitido.token,
        httponly=True,
        secure=config.cookie_secure,
        samesite=config.cookie_samesite,
        domain=config.cookie_domain or None,
        max_age=config.jwt_expires_min * 60,
        path="/",
    )


def _quitar_cookie(respuesta: Response) -> None:
    respuesta.delete_cookie(
        key=config.cookie_name,
        domain=config.cookie_domain or None,
        path="/",
        httponly=True,
        secure=config.cookie_secure,
        samesite=config.cookie_samesite,
    )


async def registrar(nombre: str, email: str, password: str, respuesta: Response) -> dict[str, Any]:
    sesion, emitido = await auth_service.registrar(nombre, email, password)
    if config.auth_cookies:
        _poner_cookie(respuesta, emitido)
    return sesion


async def acceder(email: str, password: str, respuesta: Response) -> dict[str, Any]:
    sesion, emitido = await auth_service.acceder(email, password)
    if config.auth_cookies:
        _poner_cookie(respuesta, emitido)
    return sesion


async def yo(actor: Actor) -> dict[str, Any]:
    """Devuelve el usuario **a secas**, no envuelto: `servicioApi.sesionActual`
    hace `cliente.get<Usuario>('/auth/yo')` y espera el objeto directo."""
    return await auth_service.usuario_del_token(actor.id)


async def salir(actor: Actor, respuesta: Response) -> None:
    await auth_service.salir(actor.jti, actor.id, actor.expira)
    if config.auth_cookies:
        _quitar_cookie(respuesta)
