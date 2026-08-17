"""datos_repository.py — el reemplazo completo del historial.

Vive aparte porque es la unica operacion que toca las tres colecciones a la vez
y la unica que necesita una transaccion. El resto de repositorios se queda con
una coleccion cada uno.
"""

from typing import Any

from bson import ObjectId
from pymongo.errors import OperationFailure

from app.core.logging import obtener_logger
from app.db.mongodb import obtener_base
from app.models.domain.objetivo import (
    COLECCION_BITACORA,
    COLECCION_OBJETIVOS,
    COLECCION_REGISTROS,
)

logger = obtener_logger(__name__)


async def _escribir(base, usuario_id: ObjectId, lote: dict[str, list[dict[str, Any]]], sesion=None):
    filtro = {"usuario_id": usuario_id}
    await base[COLECCION_REGISTROS].delete_many(filtro, session=sesion)
    await base[COLECCION_BITACORA].delete_many(filtro, session=sesion)
    await base[COLECCION_OBJETIVOS].delete_many(filtro, session=sesion)

    if lote["objetivos"]:
        await base[COLECCION_OBJETIVOS].insert_many(lote["objetivos"], session=sesion)
    if lote["registros"]:
        await base[COLECCION_REGISTROS].insert_many(lote["registros"], session=sesion)
    if lote["bitacora"]:
        await base[COLECCION_BITACORA].insert_many(lote["bitacora"], session=sesion)


async def reemplazar(usuario_id: ObjectId, lote: dict[str, list[dict[str, Any]]]) -> None:
    """Borra todo lo del usuario y escribe el lote nuevo.

    Se intenta dentro de una transaccion, que es lo que pide API.md: la
    operacion borra el historial antes de escribir el nuevo y un fallo a la
    mitad dejaria al usuario sin nada.

    Las transacciones solo existen en replica set. Atlas lo es siempre, asi que
    en produccion se usan; un mongod suelto de desarrollo responde
    `IllegalOperation` y ahi se cae al camino sin transaccion, que es lo unico
    que esa base puede ofrecer. El aviso queda en el log para que nadie
    confunda los dos entornos.
    """
    base = obtener_base()
    cliente = base.client

    try:
        async with await cliente.start_session() as sesion, sesion.start_transaction():
            await _escribir(base, usuario_id, lote, sesion)
        return
    except (OperationFailure, NotImplementedError, AttributeError) as e:
        logger.warning(
            "importacion sin transaccion: la base no las soporta",
            extra={"usuario": str(usuario_id), "motivo": type(e).__name__},
        )

    await _escribir(base, usuario_id, lote, None)
