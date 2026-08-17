"""main.py — el ensamblado.

Este archivo no tiene logica: crea la app, conecta las piezas y arranca. Todo
lo que decide algo vive en core, services o repositories.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import config
from app.core.exceptions import registrar_manejadores
from app.core.logging import configurar_logging, obtener_logger
from app.core.middleware import instalar as instalar_middlewares
from app.db import mongodb
from app.db.migrations import indices

configurar_logging()
logger = obtener_logger(__name__)


@asynccontextmanager
async def ciclo(app: FastAPI):
    """Conecta Mongo al arrancar y lo cierra al salir.

    Los indices se aplican aqui, no en un script aparte: `create_index` es
    idempotente y asi un despliegue nuevo nunca corre contra una base sin el
    indice unico de correos. Un script manual es un paso que alguien olvida
    justo el dia que importa.
    """
    base = await mongodb.conectar()
    await indices.aplicar(base)
    logger.info(
        "api lista",
        extra={"entorno": config.app_env, "puerto": config.app_port},
    )
    try:
        yield
    finally:
        await mongodb.desconectar()
        logger.info("api detenida")


def crear_app() -> FastAPI:
    app = FastAPI(
        title=f"{config.app_name} API",
        version="0.1.0",
        summary="Cuentas, objetivos, registros y bitacora de Hansei.",
        lifespan=ciclo,
        # La documentacion se apaga en produccion con DOCS_ENABLED=false: es un
        # mapa completo de la API servido publicamente.
        docs_url="/docs" if config.docs_enabled else None,
        redoc_url="/redoc" if config.docs_enabled else None,
        openapi_url="/openapi.json" if config.docs_enabled else None,
    )

    instalar_middlewares(app)
    registrar_manejadores(app)
    app.include_router(api_router)
    return app


app = crear_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=config.app_host,
        port=config.app_port,
        reload=not config.es_produccion,
    )
