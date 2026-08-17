"""datos_service.py — el estado completo del usuario.

Dos operaciones: armar el JSON que arranca la app (GET /datos) y reemplazar
todo el historial desde un archivo exportado (PUT /datos).
"""

from typing import Any

from bson import ObjectId

from app.core.config import config
from app.core.exceptions import DatosInvalidos
from app.core.logging import obtener_logger
from app.models.enums.categorias import VERSION_DATOS
from app.models.schemas.datos_schema import DatosEntrada
from app.repositories import (
    bitacora_repository,
    datos_repository,
    objetivo_repository,
    registro_repository,
)
from app.utils.datetime_utils import es_clave_fecha, es_futura, hoy_utc
from app.utils.response_utils import objetivo_a_json
from app.utils.validators import LARGO_NOMBRE, LARGO_NOTA, LARGO_PASO, texto_limpio

logger = obtener_logger(__name__)


async def cargar(usuario_id: ObjectId, desde: str | None = None) -> dict[str, Any]:
    """Todo el estado del usuario en una llamada.

    `desde` esta previsto en API.md como la salida cuando el historial crezca:
    el frontend pedira los ultimos ~400 dias, que es todo lo que las vistas
    necesitan. Filtra marcas y notas, nunca objetivos: un objetivo viejo sin
    marcas recientes tiene que seguir apareciendo en la lista.
    """
    objetivos = await objetivo_repository.listar(usuario_id)
    marcas = await registro_repository.listar(usuario_id, desde)
    notas = await bitacora_repository.listar(usuario_id, desde)

    registros: dict[str, dict[str, bool]] = {}
    for marca in marcas:
        objetivo_id = str(marca["objetivo_id"])
        registros.setdefault(objetivo_id, {})[marca["fecha"]] = True

    bitacora = {
        nota["fecha"]: {
            "mejora": nota.get("mejora", ""),
            "obstaculo": nota.get("obstaculo", ""),
        }
        for nota in notas
    }

    return {
        "version": VERSION_DATOS,
        "objetivos": [objetivo_a_json(o) for o in objetivos],
        # Solo los dias marcados. Un dia sin marca no aparece; no se manda
        # `false`. Con anos de historial esa diferencia es el tamano de la
        # respuesta.
        "registros": registros,
        "bitacora": bitacora,
    }


def _validar_fecha_importada(fecha: str, contexto: str) -> None:
    if not es_clave_fecha(fecha):
        raise DatosInvalidos(
            "El archivo tiene una fecha con formato invalido.",
            {"archivo": f"Revisa la fecha '{fecha}' en {contexto}. Debe ser AAAA-MM-DD."},
        )
    if es_futura(fecha):
        raise DatosInvalidos(
            "El archivo tiene fechas en el futuro.",
            {"archivo": f"La fecha '{fecha}' en {contexto} todavia no llega."},
        )


def _preparar(usuario_id: ObjectId, entrada: DatosEntrada) -> dict[str, list[dict[str, Any]]]:
    """Convierte el archivo en los documentos a insertar, o falla.

    Nada de esto toca la base: la importacion borra el historial entero, asi
    que primero se valida la forma completa y solo despues se escribe. Un
    archivo a medio validar no puede dejar al usuario sin datos.
    """
    if len(entrada.objetivos) > config.import_max_objetivos:
        raise DatosInvalidos(
            "El archivo trae demasiados objetivos.",
            {"archivo": f"El maximo es {config.import_max_objetivos}."},
        )
    if len(entrada.bitacora) > config.import_max_notas:
        raise DatosInvalidos(
            "El archivo trae demasiadas notas.",
            {"archivo": f"El maximo es {config.import_max_notas}."},
        )

    hoy = hoy_utc()

    # Los ids del archivo se reasignan: un export local trae ids como
    # 'o1a2b3c4' que no son ObjectId. El mapa conserva la relacion con
    # `registros` mientras dure la importacion; despues el frontend usa los
    # ids nuevos que devuelve la respuesta.
    mapa: dict[str, ObjectId] = {}
    objetivos: list[dict[str, Any]] = []

    for indice, obj in enumerate(entrada.objetivos):
        if obj.id in mapa:
            raise DatosInvalidos(
                "El archivo tiene dos objetivos con el mismo id.",
                {"archivo": f"El id '{obj.id}' aparece mas de una vez."},
            )
        creado = obj.creado if obj.creado and es_clave_fecha(obj.creado) else hoy
        nuevo_id = ObjectId()
        mapa[obj.id] = nuevo_id
        objetivos.append(
            {
                "_id": nuevo_id,
                "usuario_id": usuario_id,
                "nombre": texto_limpio(
                    obj.nombre, LARGO_NOMBRE, "archivo", f"el nombre del objetivo {indice + 1}"
                ),
                "categoria": obj.categoria.value,
                "paso_minimo": (obj.paso_minimo or "").strip()[:LARGO_PASO],
                "frecuencia": obj.frecuencia,
                "creado": creado,
                "archivado": bool(obj.archivado),
            }
        )

    registros: list[dict[str, Any]] = []
    total_marcas = 0
    for id_archivo, dias in entrada.registros.items():
        destino = mapa.get(id_archivo)
        # Marcas de un objetivo que el archivo no incluye. Se descartan en
        # silencio: no hay a que colgarlas y rechazar el archivo entero por
        # eso seria peor para el usuario.
        if destino is None:
            continue
        for fecha, hecho in dias.items():
            if not hecho:
                continue
            _validar_fecha_importada(fecha, f"los registros de '{id_archivo}'")
            total_marcas += 1
            if total_marcas > config.import_max_registros:
                raise DatosInvalidos(
                    "El archivo trae demasiadas marcas.",
                    {"archivo": f"El maximo es {config.import_max_registros}."},
                )
            registros.append({"usuario_id": usuario_id, "objetivo_id": destino, "fecha": fecha})

    notas: list[dict[str, Any]] = []
    for fecha, nota in entrada.bitacora.items():
        _validar_fecha_importada(fecha, "la bitacora")
        if nota.vacia:
            continue
        notas.append(
            {
                "usuario_id": usuario_id,
                "fecha": fecha,
                "mejora": nota.mejora.strip()[:LARGO_NOTA],
                "obstaculo": nota.obstaculo.strip()[:LARGO_NOTA],
            }
        )

    return {"objetivos": objetivos, "registros": registros, "bitacora": notas}


async def reemplazar(usuario_id: ObjectId, entrada: DatosEntrada) -> dict[str, Any]:
    lote = _preparar(usuario_id, entrada)
    await datos_repository.reemplazar(usuario_id, lote)

    logger.info(
        "historial reemplazado",
        extra={
            "usuario": str(usuario_id),
            "objetivos": len(lote["objetivos"]),
            "registros": len(lote["registros"]),
            "notas": len(lote["bitacora"]),
        },
    )

    # Se relee de la base en vez de devolver el lote preparado. Lo que el
    # frontend adopta como verdad tiene que ser lo que quedo guardado, no lo
    # que se penso guardar.
    return await cargar(usuario_id)
