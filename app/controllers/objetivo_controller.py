"""objetivo_controller.py — casos de uso de objetivos y marcas.

Aqui se valida lo que viene de la URL (ids y fechas) antes de dejar pasar nada
al servicio.
"""

from typing import Any

from app.core.dependencies import Actor
from app.models.schemas.objetivo_schema import ObjetivoCambios, ObjetivoEntrada
from app.services import objetivo_service
from app.utils.validators import clave_fecha, id_objeto


async def crear(actor: Actor, entrada: ObjetivoEntrada) -> dict[str, Any]:
    return await objetivo_service.crear(actor.id, entrada)


async def actualizar(actor: Actor, objetivo_id: str, cambios: ObjetivoCambios) -> dict[str, Any]:
    return await objetivo_service.actualizar(actor.id, id_objeto(objetivo_id, "objetivo"), cambios)


async def borrar(actor: Actor, objetivo_id: str) -> None:
    await objetivo_service.borrar(actor.id, id_objeto(objetivo_id, "objetivo"))


async def marcar(actor: Actor, objetivo_id: str, fecha: str, hecho: bool) -> None:
    # La interfaz ya deshabilita los dias futuros, pero eso es interfaz: la
    # regla vive aqui, donde nadie la puede saltar con curl.
    await objetivo_service.marcar(
        actor.id, id_objeto(objetivo_id, "objetivo"), clave_fecha(fecha), hecho
    )
