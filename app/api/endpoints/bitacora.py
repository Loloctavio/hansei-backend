"""bitacora.py — /bitacora/{fecha}."""

from fastapi import APIRouter, Response, status

from app.controllers import datos_controller
from app.core.dependencies import UsuarioActual
from app.models.schemas.bitacora_schema import NotaEntrada
from app.utils.response_utils import sin_contenido

router = APIRouter(prefix="/bitacora", tags=["bitacora"])


@router.put(
    "/{fecha}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Guardar la nota de un dia",
)
async def guardar(actor: UsuarioActual, fecha: str, cuerpo: NotaEntrada) -> Response:
    # Si los dos campos llegan vacios se borra la nota del dia en vez de
    # guardar una en blanco.
    await datos_controller.guardar_nota(actor, fecha, cuerpo)
    return sin_contenido()
