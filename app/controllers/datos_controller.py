"""datos_controller.py — casos de uso del estado completo y de la bitacora."""

from typing import Any

from app.core.dependencies import Actor
from app.models.schemas.bitacora_schema import NotaEntrada
from app.models.schemas.datos_schema import DatosEntrada
from app.services import bitacora_service, datos_service
from app.utils.validators import clave_fecha


async def cargar(actor: Actor, desde: str | None = None) -> dict[str, Any]:
    if desde is not None:
        # Se permite el futuro aqui: `desde` es un limite inferior, no un dia
        # que se este marcando. Pedir a partir de manana es raro pero valido, y
        # devuelve vacio.
        desde = clave_fecha(desde, permitir_futuro=True)
    return await datos_service.cargar(actor.id, desde)


async def reemplazar(actor: Actor, entrada: DatosEntrada) -> dict[str, Any]:
    return await datos_service.reemplazar(actor.id, entrada)


async def guardar_nota(actor: Actor, fecha: str, nota: NotaEntrada) -> None:
    await bitacora_service.guardar(actor.id, clave_fecha(fecha), nota)
