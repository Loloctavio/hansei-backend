"""registro_repository.py — acceso a la coleccion `registros`.

Un documento por dia marcado. Los dias sin marcar no existen: el frontend
nunca manda `false` para que se guarde, lo manda para que se borre.
"""

from contextlib import suppress
from typing import Any

from bson import ObjectId
from pymongo import UpdateOne
from pymongo.errors import BulkWriteError, DuplicateKeyError

from app.db.mongodb import obtener_base
from app.models.domain.objetivo import COLECCION_REGISTROS


def _coleccion():
    return obtener_base()[COLECCION_REGISTROS]


async def marcar(usuario_id: ObjectId, objetivo_id: ObjectId, fecha: str) -> None:
    """Sella el dia. Idempotente: mandar `true` dos veces deja una sola marca.

    El upsert mas el indice unico cubren las dos carreras posibles. Aun asi se
    atrapa DuplicateKeyError: dos upserts simultaneos con la misma llave pueden
    intentar insertar los dos, y el que pierde tiene que salir en silencio en
    vez de devolver un 500 por algo que ya esta como el usuario queria.
    """
    llave = {"usuario_id": usuario_id, "objetivo_id": objetivo_id, "fecha": fecha}
    with suppress(DuplicateKeyError):
        await _coleccion().update_one(llave, {"$setOnInsert": llave}, upsert=True)


async def desmarcar(usuario_id: ObjectId, objetivo_id: ObjectId, fecha: str) -> None:
    """Quita el sello. Borrar un dia que no estaba marcado no es un error."""
    await _coleccion().delete_one(
        {"usuario_id": usuario_id, "objetivo_id": objetivo_id, "fecha": fecha}
    )


async def listar(usuario_id: ObjectId, desde: str | None = None) -> list[dict[str, Any]]:
    filtro: dict[str, Any] = {"usuario_id": usuario_id}
    if desde:
        # Las fechas son 'AAAA-MM-DD', asi que el orden lexicografico y el
        # cronologico coinciden y $gte funciona sobre la cadena.
        filtro["fecha"] = {"$gte": desde}
    cursor = _coleccion().find(filtro)
    return [doc async for doc in cursor]


async def crear_muchos(documentos: list[dict[str, Any]]) -> int:
    """Inserta el lote de la importacion. `ordered=False` para que un duplicado
    no aborte los que vienen detras."""
    if not documentos:
        return 0
    try:
        resultado = await _coleccion().insert_many(documentos, ordered=False)
        return len(resultado.inserted_ids)
    except BulkWriteError as e:
        return int(e.details.get("nInserted", 0))


async def sincronizar(operaciones: list[UpdateOne]) -> None:
    if operaciones:
        await _coleccion().bulk_write(operaciones, ordered=False)


async def borrar_de_objetivo(usuario_id: ObjectId, objetivo_id: ObjectId) -> int:
    resultado = await _coleccion().delete_many(
        {"usuario_id": usuario_id, "objetivo_id": objetivo_id}
    )
    return resultado.deleted_count


async def borrar_todos(usuario_id: ObjectId) -> int:
    resultado = await _coleccion().delete_many({"usuario_id": usuario_id})
    return resultado.deleted_count


async def contar(usuario_id: ObjectId) -> int:
    return await _coleccion().count_documents({"usuario_id": usuario_id})
