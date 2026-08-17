"""objetivo_repository.py — acceso a la coleccion `objetivos`.

Todos los filtros llevan `usuario_id`. No hay ni una consulta por id a secas:
asi es imposible que un olvido convierta un id ajeno en una lectura valida.
"""

from typing import Any

from bson import ObjectId
from pymongo import ReturnDocument

from app.db.mongodb import obtener_base
from app.models.domain.objetivo import COLECCION_OBJETIVOS


def _coleccion():
    return obtener_base()[COLECCION_OBJETIVOS]


async def listar(usuario_id: ObjectId) -> list[dict[str, Any]]:
    cursor = _coleccion().find({"usuario_id": usuario_id}).sort("creado", 1)
    return [doc async for doc in cursor]


async def por_id(usuario_id: ObjectId, objetivo_id: ObjectId) -> dict[str, Any] | None:
    return await _coleccion().find_one({"_id": objetivo_id, "usuario_id": usuario_id})


async def crear(documento: dict[str, Any]) -> dict[str, Any]:
    resultado = await _coleccion().insert_one(documento)
    documento["_id"] = resultado.inserted_id
    return documento


async def crear_muchos(documentos: list[dict[str, Any]]) -> list[Any]:
    if not documentos:
        return []
    resultado = await _coleccion().insert_many(documentos)
    return list(resultado.inserted_ids)


async def actualizar(
    usuario_id: ObjectId, objetivo_id: ObjectId, cambios: dict[str, Any]
) -> dict[str, Any] | None:
    """Aplica los cambios y devuelve el documento ya actualizado, o None si no
    es del usuario. Un solo viaje a la base gracias a `after`; leer y despues
    escribir dejaria un hueco entre las dos operaciones."""
    return await _coleccion().find_one_and_update(
        {"_id": objetivo_id, "usuario_id": usuario_id},
        {"$set": cambios},
        return_document=ReturnDocument.AFTER,
    )


async def borrar(usuario_id: ObjectId, objetivo_id: ObjectId) -> bool:
    resultado = await _coleccion().delete_one({"_id": objetivo_id, "usuario_id": usuario_id})
    return resultado.deleted_count > 0


async def borrar_todos(usuario_id: ObjectId) -> int:
    resultado = await _coleccion().delete_many({"usuario_id": usuario_id})
    return resultado.deleted_count


async def existe(usuario_id: ObjectId, objetivo_id: ObjectId) -> bool:
    return (
        await _coleccion().count_documents({"_id": objetivo_id, "usuario_id": usuario_id}, limit=1)
        > 0
    )


async def contar(usuario_id: ObjectId) -> int:
    return await _coleccion().count_documents({"usuario_id": usuario_id})


async def retroceder_creado(usuario_id: ObjectId, objetivo_id: ObjectId, fecha: str) -> None:
    """Adelanta el `creado` hacia atras si aparece una marca anterior.

    El filtro lleva `creado: {$gt: fecha}` para que la escritura solo ocurra
    cuando de verdad hace falta: en el caso normal Mongo no encuentra nada que
    actualizar y no toca el documento.
    """
    await _coleccion().update_one(
        {"_id": objetivo_id, "usuario_id": usuario_id, "creado": {"$gt": fecha}},
        {"$set": {"creado": fecha}},
    )
