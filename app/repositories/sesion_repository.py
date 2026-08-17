"""sesion_repository.py — tokens revocados por /auth/salir.

Un JWT no se puede "borrar": una vez firmado es valido hasta que expira. Para
que cerrar sesion signifique algo se guarda el `jti` del token en una lista
negra y se comprueba en cada peticion.

La lista es pequena por construccion: el indice TTL borra cada entrada cuando
el token que representa ya habria expirado por su cuenta.
"""

from contextlib import suppress
from datetime import datetime

from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from app.db.migrations.indices import COLECCION_SESIONES
from app.db.mongodb import obtener_base


def _coleccion():
    return obtener_base()[COLECCION_SESIONES]


async def revocar(jti: str, usuario_id: ObjectId, expira: datetime) -> None:
    # Salir dos veces con el mismo token es exactamente lo que el usuario
    # queria las dos veces, asi que el duplicado no es un error.
    with suppress(DuplicateKeyError):
        await _coleccion().insert_one({"jti": jti, "usuario_id": usuario_id, "expira": expira})


async def esta_revocado(jti: str) -> bool:
    return await _coleccion().count_documents({"jti": jti}, limit=1) > 0


async def revocar_todas(usuario_id: ObjectId) -> int:
    resultado = await _coleccion().delete_many({"usuario_id": usuario_id})
    return resultado.deleted_count
