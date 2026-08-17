"""bitacora_repository.py — acceso a la coleccion `bitacora`.

Una nota por dia y por usuario. La combinacion vacia no se guarda: se borra.
"""

from typing import Any

from bson import ObjectId

from app.db.mongodb import obtener_base
from app.models.domain.objetivo import COLECCION_BITACORA


def _coleccion():
    return obtener_base()[COLECCION_BITACORA]


async def guardar(usuario_id: ObjectId, fecha: str, mejora: str, obstaculo: str) -> None:
    await _coleccion().update_one(
        {"usuario_id": usuario_id, "fecha": fecha},
        {"$set": {"mejora": mejora, "obstaculo": obstaculo}},
        upsert=True,
    )


async def borrar(usuario_id: ObjectId, fecha: str) -> None:
    await _coleccion().delete_one({"usuario_id": usuario_id, "fecha": fecha})


async def listar(usuario_id: ObjectId, desde: str | None = None) -> list[dict[str, Any]]:
    filtro: dict[str, Any] = {"usuario_id": usuario_id}
    if desde:
        filtro["fecha"] = {"$gte": desde}
    cursor = _coleccion().find(filtro)
    return [doc async for doc in cursor]


async def crear_muchas(documentos: list[dict[str, Any]]) -> int:
    if not documentos:
        return 0
    resultado = await _coleccion().insert_many(documentos, ordered=False)
    return len(resultado.inserted_ids)


async def borrar_todas(usuario_id: ObjectId) -> int:
    resultado = await _coleccion().delete_many({"usuario_id": usuario_id})
    return resultado.deleted_count
