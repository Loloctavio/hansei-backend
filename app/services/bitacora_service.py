"""bitacora_service.py — la nota de un dia."""

from bson import ObjectId

from app.models.schemas.bitacora_schema import NotaEntrada
from app.repositories import bitacora_repository
from app.utils.validators import LARGO_NOTA, texto_limpio


async def guardar(usuario_id: ObjectId, fecha: str, nota: NotaEntrada) -> None:
    """Guarda la nota, o la borra si llega vacia.

    Guardar una nota en blanco haria que el dia apareciera en la bitacora con
    nada dentro. El frontend manda los dos campos vacios justamente para que
    ese dia desaparezca.
    """
    if nota.vacia:
        await bitacora_repository.borrar(usuario_id, fecha)
        return

    await bitacora_repository.guardar(
        usuario_id,
        fecha,
        texto_limpio(nota.mejora, LARGO_NOTA, "mejora", "la mejora", obligatorio=False),
        texto_limpio(nota.obstaculo, LARGO_NOTA, "obstaculo", "el obstaculo", obligatorio=False),
    )
