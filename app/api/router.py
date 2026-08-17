"""router.py — el unico sitio donde se arman las rutas.

Sin prefijo global: API.md define las rutas en la raiz (`/datos`, no
`/api/v1/datos`) y el frontend construye las URLs concatenando VITE_API_URL con
esas rutas tal cual. Meter un prefijo aqui romperia el cliente sin que se note
hasta la primera peticion.
"""

from fastapi import APIRouter

from app.api.endpoints import auth, bitacora, datos, health, objetivos

api_router = APIRouter()

api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(datos.router)
api_router.include_router(objetivos.router)
api_router.include_router(bitacora.router)
