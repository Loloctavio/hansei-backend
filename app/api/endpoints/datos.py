"""datos.py — /datos.

`GET /datos` es el arranque de la app: todo el estado del usuario en una sola
llamada. `PUT /datos` es la importacion, y es destructiva.
"""

from fastapi import APIRouter, Query

from app.controllers import datos_controller
from app.core.dependencies import UsuarioActual
from app.models.schemas.datos_schema import DatosEntrada, DatosSalida

router = APIRouter(prefix="/datos", tags=["datos"])


@router.get("", response_model=DatosSalida, summary="Todo el estado del usuario")
async def cargar(
    actor: UsuarioActual,
    desde: str | None = Query(
        default=None,
        description=(
            "AAAA-MM-DD. Recorta marcas y notas a partir de ese dia; los "
            "objetivos vienen completos. Previsto para cuando el historial "
            "crezca: el frontend pedira los ultimos ~400 dias."
        ),
    ),
):
    return await datos_controller.cargar(actor, desde)


@router.put("", response_model=DatosSalida, summary="Reemplazar todo el historial")
async def reemplazar(actor: UsuarioActual, cuerpo: DatosEntrada):
    """Lo que usa *Importar datos*.

    Borra el historial del usuario y escribe el del archivo. La forma completa
    se valida antes de escribir y el borrado mas la insercion van en una
    transaccion; los ids del archivo se reasignan y la respuesta trae la
    verdad de lo que quedo guardado.
    """
    return await datos_controller.reemplazar(actor, cuerpo)
