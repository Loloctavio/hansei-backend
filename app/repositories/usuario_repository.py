"""usuario_repository.py — acceso a la coleccion `usuarios`.

Los repositorios son la unica capa que sabe que existe Mongo. Los servicios
reciben y devuelven diccionarios y ObjectId, nunca cursores ni filtros.
"""

from datetime import UTC, datetime
from typing import Any

from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from app.db.mongodb import obtener_base
from app.models.domain.usuario import COLECCION


def _coleccion():
    return obtener_base()[COLECCION]


async def por_email(email: str) -> dict[str, Any] | None:
    return await _coleccion().find_one({"email": email})


async def por_id(usuario_id: ObjectId) -> dict[str, Any] | None:
    return await _coleccion().find_one({"_id": usuario_id})


async def crear(email: str, nombre: str, password_hash: str) -> dict[str, Any] | None:
    """Devuelve el usuario creado, o None si el correo ya existia.

    Hay dos defensas contra el correo duplicado y las dos hacen falta:

    - La consulta previa cubre el caso normal, que es el 99.9%: alguien se
      registra con un correo que ya uso.
    - El indice unico cubre la carrera. Entre el `find_one` y el `insert_one`
      cabe otra peticion con el mismo correo, y esa ventana es justo la que
      encuentran dos clics rapidos en "Crear cuenta". Sin el indice, ahi se
      crean dos cuentas y la segunda queda inaccesible.
    """
    if await por_email(email) is not None:
        return None

    documento = {
        "email": email,
        "nombre": nombre,
        "password_hash": password_hash,
        "creado": datetime.now(UTC),
    }
    try:
        resultado = await _coleccion().insert_one(documento)
    except DuplicateKeyError:
        return None
    documento["_id"] = resultado.inserted_id
    return documento


async def actualizar_hash(usuario_id: ObjectId, password_hash: str) -> None:
    await _coleccion().update_one({"_id": usuario_id}, {"$set": {"password_hash": password_hash}})
