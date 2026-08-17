"""objetivos.py — /objetivos/*.

Ninguna ruta lleva el id del usuario: sale del token. El `{objetivo_id}` de la
URL siempre se cruza contra el dueno antes de tocar nada.
"""

from fastapi import APIRouter, Response, status

from app.controllers import objetivo_controller
from app.core.dependencies import UsuarioActual
from app.models.schemas.objetivo_schema import (
    MarcaEntrada,
    ObjetivoCambios,
    ObjetivoEntrada,
    ObjetivoSalida,
)
from app.utils.response_utils import sin_contenido

router = APIRouter(prefix="/objetivos", tags=["objetivos"])


@router.post(
    "",
    response_model=ObjetivoSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Crear objetivo",
)
async def crear(actor: UsuarioActual, cuerpo: ObjetivoEntrada):
    # Se devuelve el objetivo completo con el id y el `creado` que asigna el
    # servidor: el frontend adopta lo que responda, no lo que mando.
    return await objetivo_controller.crear(actor, cuerpo)


@router.patch("/{objetivo_id}", response_model=ObjetivoSalida, summary="Editar o archivar")
async def actualizar(actor: UsuarioActual, objetivo_id: str, cuerpo: ObjetivoCambios):
    # Archivar y reactivar son este mismo endpoint con {"archivado": true|false}.
    return await objetivo_controller.actualizar(actor, objetivo_id, cuerpo)


@router.delete(
    "/{objetivo_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Borrar objetivo y sus marcas",
)
async def borrar(actor: UsuarioActual, objetivo_id: str) -> Response:
    await objetivo_controller.borrar(actor, objetivo_id)
    return sin_contenido()


@router.put(
    "/{objetivo_id}/registros/{fecha}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Sellar o quitar el sello de un dia",
)
async def marcar(
    actor: UsuarioActual, objetivo_id: str, fecha: str, cuerpo: MarcaEntrada
) -> Response:
    # Idempotente a proposito: mandar `true` dos veces deja una sola marca y
    # `false` sobre un dia sin marcar no es un error. Asi dos clics rapidos o
    # un reintento de red no corrompen nada.
    await objetivo_controller.marcar(actor, objetivo_id, fecha, cuerpo.hecho)
    return sin_contenido()
