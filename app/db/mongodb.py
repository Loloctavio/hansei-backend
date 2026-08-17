"""mongodb.py — la conexion, una sola para todo el proceso.

Motor abre su propio pool y es seguro compartirlo entre peticiones: crear un
cliente por peticion abre una conexion TCP y una negociacion TLS nuevas cada
vez, que contra Atlas se nota de inmediato.
"""

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo.errors import PyMongoError

from app.core.config import config
from app.core.logging import obtener_logger

logger = obtener_logger(__name__)

_cliente: AsyncIOMotorClient | None = None
_base: AsyncIOMotorDatabase | None = None


async def conectar() -> AsyncIOMotorDatabase:
    """Abre el cliente y comprueba que la base responde.

    El ping es deliberado: sin el, Motor conecta perezosamente y un
    MONGO_URI malo no se nota hasta la primera peticion de un usuario. Es mejor
    que el contenedor no arranque a que arranque roto.
    """
    global _cliente, _base

    if _base is not None:
        return _base

    _cliente = AsyncIOMotorClient(
        config.uri_mongo,
        serverSelectionTimeoutMS=config.mongo_timeout_ms,
        connectTimeoutMS=config.mongo_timeout_ms,
        appname=config.app_name,
        tz_aware=True,
    )
    _base = _cliente[config.mongo_db]

    try:
        await _cliente.admin.command("ping")
    except PyMongoError:
        _cliente.close()
        _cliente = None
        _base = None
        logger.error("no se pudo conectar a mongo", extra={"base": config.mongo_db})
        raise

    logger.info("mongo conectado", extra={"base": config.mongo_db})
    return _base


async def desconectar() -> None:
    global _cliente, _base
    if _cliente is not None:
        _cliente.close()
    _cliente = None
    _base = None


def obtener_base() -> AsyncIOMotorDatabase:
    """La base ya conectada. Falla ruidosamente si alguien la pide antes del
    lifespan: es un error de programacion, no algo que deba degradarse."""
    if _base is None:
        raise RuntimeError("Mongo no esta conectado. Falta el lifespan de la app.")
    return _base


def fijar_base(base: AsyncIOMotorDatabase | None) -> None:
    """Punto de entrada para los tests, que inyectan una base falsa."""
    global _base
    _base = base


async def esta_viva() -> bool:
    """Para /health. Devuelve bool en vez de levantar: el endpoint de salud
    tiene que responder aunque la base este caida, si no el orquestador no
    puede distinguir 'proceso muerto' de 'base caida'."""
    try:
        if _cliente is None:
            return False
        await _cliente.admin.command("ping")
        return True
    except PyMongoError:
        return False
