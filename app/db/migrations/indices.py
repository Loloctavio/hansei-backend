"""indices.py — las "migraciones" de una base sin esquema.

Mongo no necesita crear tablas, pero si necesita indices, y esos si son un
cambio de estructura que hay que versionar y aplicar al desplegar. Se corren
en el arranque: `create_index` es idempotente, asi que repetirlo no cuesta
nada mas que una comprobacion.

Los tres unicos son los que sostienen las reglas del contrato:

- `usuarios.email` unico impide dos cuentas con el mismo correo aunque dos
  registros entren a la vez. Comprobarlo antes de insertar no basta: entre la
  comprobacion y el insert cabe otra peticion.
- `registros` unico por (usuario, objetivo, fecha) es lo que hace idempotente
  el sellado. Dos clics rapidos dejan una sola marca porque la base no admite
  la segunda, no porque el codigo llegue a tiempo.
- `bitacora` unico por (usuario, fecha): una nota por dia.
"""

from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING

from app.core.logging import obtener_logger
from app.models.domain.objetivo import (
    COLECCION_BITACORA,
    COLECCION_OBJETIVOS,
    COLECCION_REGISTROS,
)
from app.models.domain.usuario import COLECCION as COLECCION_USUARIOS

logger = obtener_logger(__name__)

COLECCION_SESIONES = "sesiones_revocadas"


async def aplicar(base: AsyncIOMotorDatabase) -> None:
    await base[COLECCION_USUARIOS].create_index(
        [("email", ASCENDING)], unique=True, name="usuarios_email_unico"
    )

    await base[COLECCION_OBJETIVOS].create_index(
        [("usuario_id", ASCENDING), ("archivado", ASCENDING)], name="objetivos_por_usuario"
    )

    await base[COLECCION_REGISTROS].create_index(
        [("usuario_id", ASCENDING), ("objetivo_id", ASCENDING), ("fecha", ASCENDING)],
        unique=True,
        name="registros_unicos",
    )
    # GET /datos pide las marcas del usuario ordenadas por fecha descendente
    # para poder recortar a los ultimos ~400 dias sin traer todo el historial.
    await base[COLECCION_REGISTROS].create_index(
        [("usuario_id", ASCENDING), ("fecha", DESCENDING)], name="registros_por_fecha"
    )

    await base[COLECCION_BITACORA].create_index(
        [("usuario_id", ASCENDING), ("fecha", ASCENDING)],
        unique=True,
        name="bitacora_unica",
    )

    # Los tokens revocados por /auth/salir. El TTL los borra solos cuando el
    # JWT ya expiro: despues de eso el token se rechaza por `exp` y guardarlo
    # solo ocupa espacio.
    await base[COLECCION_SESIONES].create_index([("jti", ASCENDING)], unique=True, name="jti_unico")
    await base[COLECCION_SESIONES].create_index(
        [("expira", ASCENDING)], expireAfterSeconds=0, name="sesiones_ttl"
    )

    logger.info("indices aplicados")
