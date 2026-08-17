"""auth_service.py — cuentas y sesiones.

Todo lo que decide si alguien entra o no vive aqui. Los endpoints solo pasan
el cuerpo y devuelven lo que salga.
"""

from typing import Any

from bson import ObjectId

from app.core.config import config
from app.core.exceptions import CorreoRegistrado, CredencialesInvalidas, NoAutorizado
from app.core.logging import obtener_logger
from app.core.security import (
    TokenEmitido,
    crear_token,
    hashear_password,
    necesita_rehash,
    normalizar_email,
    validar_password,
    verificar_password,
)
from app.repositories import sesion_repository, usuario_repository
from app.utils.datetime_utils import a_iso
from app.utils.response_utils import usuario_a_json
from app.utils.validators import texto_limpio

logger = obtener_logger(__name__)


def _sesion(usuario: dict[str, Any], emitido: TokenEmitido) -> dict[str, Any]:
    return {
        "usuario": usuario_a_json(usuario),
        # En modo cookie el token no viaja en el cuerpo: va en el Set-Cookie y
        # el cliente no tiene nada que guardar ni que pueda leer un XSS.
        "token": None if config.auth_cookies else emitido.token,
        "expira": a_iso(emitido.expira),
    }


async def registrar(nombre: str, email: str, password: str) -> tuple[dict[str, Any], TokenEmitido]:
    nombre = texto_limpio(nombre, 120, "nombre", "tu nombre")
    email = normalizar_email(email)
    validar_password(password)

    usuario = await usuario_repository.crear(
        email=email, nombre=nombre, password_hash=hashear_password(password)
    )
    if usuario is None:
        raise CorreoRegistrado()

    emitido = crear_token(str(usuario["_id"]))
    logger.info("cuenta creada", extra={"usuario": str(usuario["_id"])})
    return _sesion(usuario, emitido), emitido


async def acceder(email: str, password: str) -> tuple[dict[str, Any], TokenEmitido]:
    usuario = await usuario_repository.por_email(normalizar_email(email))

    # `verificar_password` se llama siempre, incluso sin usuario: contra un hash
    # senuelo. Si se saliera antes, el tiempo de respuesta diria en voz alta
    # cuales correos existen.
    guardado = usuario.get("password_hash") if usuario else None
    if not verificar_password(password, guardado):
        raise CredencialesInvalidas()

    assert usuario is not None  # verificar_password ya devolvio False sin usuario

    # El login es el unico momento con la contrasena en claro, asi que es el
    # unico momento para reforzar un hash viejo si argon2 subio sus parametros.
    if necesita_rehash(usuario["password_hash"]):
        await usuario_repository.actualizar_hash(usuario["_id"], hashear_password(password))

    emitido = crear_token(str(usuario["_id"]))
    return _sesion(usuario, emitido), emitido


async def usuario_del_token(usuario_id: ObjectId) -> dict[str, Any]:
    usuario = await usuario_repository.por_id(usuario_id)
    if usuario is None:
        # El token es valido pero la cuenta ya no esta. Es 401 y no 404: lo que
        # el frontend tiene que hacer es tirar el token y mandar a la pantalla
        # de acceso, que es justo lo que hace con un 401.
        raise NoAutorizado("Tu cuenta ya no esta disponible.")
    return usuario_a_json(usuario)


async def salir(jti: str, usuario_id: ObjectId, expira) -> None:
    await sesion_repository.revocar(jti, usuario_id, expira)
