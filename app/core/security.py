"""security.py — hash de contrasenas y firma de tokens.

La contrasena llega en claro sobre HTTPS y se hashea aqui con argon2id, tal
como dice API.md. El frontend no la transforma: cualquier hash del lado del
cliente seria teatro, porque el hash se convierte en la contrasena real.
"""

import secrets
import unicodedata
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.core.config import config
from app.core.exceptions import DatosInvalidos, NoAutorizado

_hasher = PasswordHasher()

# Un hash real contra el que verificar cuando el correo no existe. Sin esto,
# el login responde en microsegundos para correos inexistentes y en decenas de
# milisegundos para los reales: eso solo es una lista de usuarios servida por
# cronometro.
_HASH_SENUELO = _hasher.hash("senuelo-para-igualar-tiempos")


def hashear_password(password: str) -> str:
    return _hasher.hash(password)


def verificar_password(password: str, hash_guardado: str | None) -> bool:
    try:
        _hasher.verify(hash_guardado or _HASH_SENUELO, password)
        return hash_guardado is not None
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def necesita_rehash(hash_guardado: str) -> bool:
    """True cuando el hash se creo con parametros mas debiles que los actuales.
    Se aprovecha el login, que es el unico momento con la contrasena en claro."""
    try:
        return _hasher.check_needs_rehash(hash_guardado)
    except InvalidHashError:
        return True


def validar_password(password: str) -> None:
    """Politica minima. Cualquier fallo sale como 400 con `campos`, que es lo
    que el formulario pinta debajo del input."""
    minimo = config.password_min_length
    if len(password) < minimo:
        raise DatosInvalidos(
            "La contrasena es demasiado corta.",
            {"password": f"Usa al menos {minimo} caracteres."},
        )
    if len(password) > 256:
        raise DatosInvalidos(
            "La contrasena es demasiado larga.",
            {"password": "Usa como maximo 256 caracteres."},
        )
    if password.strip() == "":
        raise DatosInvalidos(
            "La contrasena no puede ser solo espacios.",
            {"password": "Escribe una contrasena."},
        )


def normalizar_email(email: str) -> str:
    """Minusculas y NFKC. Sin esto, `Octavio@x.com` y `octavio@x.com` crean dos
    cuentas y el indice unico no lo impide."""
    return unicodedata.normalize("NFKC", email).strip().lower()


# ---------- tokens ----------


@dataclass(frozen=True)
class TokenEmitido:
    token: str
    jti: str
    expira: datetime


def crear_token(usuario_id: str) -> TokenEmitido:
    ahora = datetime.now(UTC)
    expira = ahora + timedelta(minutes=config.jwt_expires_min)
    jti = uuid.uuid4().hex
    cuerpo = {
        "sub": usuario_id,
        "jti": jti,
        "iat": int(ahora.timestamp()),
        "exp": int(expira.timestamp()),
        "iss": config.jwt_issuer,
        "aud": config.jwt_audience,
    }
    token = jwt.encode(cuerpo, config.jwt_secret, algorithm=config.jwt_algorithm)
    return TokenEmitido(token=token, jti=jti, expira=expira)


def leer_token(token: str) -> dict:
    """Devuelve el contenido del token o levanta 401. Cualquier motivo de fallo
    da el mismo error: al cliente solo le sirve saber que tiene que volver a
    entrar."""
    try:
        return jwt.decode(
            token,
            config.jwt_secret,
            algorithms=[config.jwt_algorithm],
            audience=config.jwt_audience,
            issuer=config.jwt_issuer,
            options={"require": ["exp", "sub", "jti"]},
        )
    except jwt.PyJWTError as e:
        raise NoAutorizado() from e


def secreto_aleatorio(bytes_: int = 32) -> str:
    """Para generar un JWT_SECRET decente desde la linea de comandos."""
    return secrets.token_urlsafe(bytes_)
