"""auth.py — /auth/*.

Las rutas de aqui son las unicas publicas de la API junto con /health. Todo lo
demas exige el token.
"""

from fastapi import APIRouter, Response, status

from app.controllers import auth_controller
from app.core.dependencies import UsuarioActual
from app.models.schemas.auth_schema import (
    AccesoEntrada,
    RegistroEntrada,
    SesionSalida,
    UsuarioSalida,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/registro",
    response_model=SesionSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Crear cuenta",
)
async def registro(cuerpo: RegistroEntrada, respuesta: Response):
    # `respuesta` viene inyectada: FastAPI mezcla sus cabeceras en la respuesta
    # final, que es como sale el Set-Cookie del modo httpOnly sin dejar de
    # devolver un dict normal.
    return await auth_controller.registrar(
        cuerpo.nombre, str(cuerpo.email), cuerpo.password, respuesta
    )


@router.post("/acceso", response_model=SesionSalida, summary="Entrar")
async def acceso(cuerpo: AccesoEntrada, respuesta: Response):
    return await auth_controller.acceder(str(cuerpo.email), cuerpo.password, respuesta)


@router.get("/yo", response_model=UsuarioSalida, summary="El usuario del token")
async def yo(actor: UsuarioActual):
    return await auth_controller.yo(actor)


@router.post("/salir", status_code=status.HTTP_204_NO_CONTENT, summary="Cerrar sesion")
async def salir(actor: UsuarioActual):
    # Aqui la respuesta se construye a mano en vez de inyectarla: cuando el
    # endpoint devuelve un Response propio, FastAPI lo usa tal cual y no mezcla
    # las cabeceras del inyectado, asi que la cookie se borraria en el objeto
    # equivocado.
    respuesta = Response(status_code=status.HTTP_204_NO_CONTENT)
    await auth_controller.salir(actor, respuesta)
    return respuesta
