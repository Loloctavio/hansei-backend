"""objetivo_service.py — objetivos y sus marcas."""

from typing import Any

from bson import ObjectId

from app.core.exceptions import DatosInvalidos, NoEncontrado
from app.models.schemas.objetivo_schema import ObjetivoCambios, ObjetivoEntrada
from app.repositories import objetivo_repository, registro_repository
from app.utils.datetime_utils import hoy_utc
from app.utils.response_utils import objetivo_a_json
from app.utils.validators import LARGO_NOMBRE, LARGO_PASO, texto_limpio

MAX_OBJETIVOS = 300


async def listar(usuario_id: ObjectId) -> list[dict[str, Any]]:
    return [objetivo_a_json(d) for d in await objetivo_repository.listar(usuario_id)]


async def crear(usuario_id: ObjectId, entrada: ObjetivoEntrada) -> dict[str, Any]:
    if await objetivo_repository.contar(usuario_id) >= MAX_OBJETIVOS:
        raise DatosInvalidos(
            "Llegaste al limite de objetivos. Archiva o borra alguno antes de crear otro."
        )

    documento = {
        "usuario_id": usuario_id,
        "nombre": texto_limpio(entrada.nombre, LARGO_NOMBRE, "nombre", "el nombre"),
        "categoria": entrada.categoria.value,
        "paso_minimo": texto_limpio(
            entrada.paso_minimo, LARGO_PASO, "pasoMinimo", "el paso minimo"
        ),
        "frecuencia": entrada.frecuencia,
        # El servidor no sabe en que huso esta el usuario, asi que usa el dia
        # UTC. Puede quedar un dia adelantado para quien crea el objetivo de
        # noche en America; `marcar` lo corrige solo en cuanto llega la primera
        # marca anterior a esta fecha.
        "creado": hoy_utc(),
        "archivado": False,
    }
    return objetivo_a_json(await objetivo_repository.crear(documento))


async def actualizar(
    usuario_id: ObjectId, objetivo_id: ObjectId, cambios: ObjetivoCambios
) -> dict[str, Any]:
    # exclude_unset distingue "no mandaron el campo" de "lo mandaron vacio".
    # Sin esto, un PATCH que solo archiva borraria el nombre.
    crudos = cambios.model_dump(exclude_unset=True, exclude_none=True)
    if not crudos:
        raise DatosInvalidos("No mandaste ningun cambio.")

    aplicar: dict[str, Any] = {}
    if "nombre" in crudos:
        aplicar["nombre"] = texto_limpio(crudos["nombre"], LARGO_NOMBRE, "nombre", "el nombre")
    if "paso_minimo" in crudos:
        aplicar["paso_minimo"] = texto_limpio(
            crudos["paso_minimo"], LARGO_PASO, "pasoMinimo", "el paso minimo"
        )
    if "categoria" in crudos:
        aplicar["categoria"] = crudos["categoria"].value
    if "frecuencia" in crudos:
        aplicar["frecuencia"] = crudos["frecuencia"]
    if "archivado" in crudos:
        aplicar["archivado"] = bool(crudos["archivado"])

    documento = await objetivo_repository.actualizar(usuario_id, objetivo_id, aplicar)
    if documento is None:
        raise NoEncontrado("Ese objetivo ya no existe.")
    return objetivo_a_json(documento)


async def borrar(usuario_id: ObjectId, objetivo_id: ObjectId) -> None:
    """Borra el objetivo y todas sus marcas.

    Los registros se borran primero. Si el proceso muere entre las dos
    operaciones, quedan marcas huerfanas de un objetivo que sigue existiendo
    —invisible pero recuperable— en vez de un objetivo sin historial. El orden
    inverso perderia datos del usuario ante el mismo fallo.
    """
    await registro_repository.borrar_de_objetivo(usuario_id, objetivo_id)
    if not await objetivo_repository.borrar(usuario_id, objetivo_id):
        raise NoEncontrado("Ese objetivo ya no existe.")


async def marcar(usuario_id: ObjectId, objetivo_id: ObjectId, fecha: str, hecho: bool) -> None:
    """Sella o quita el sello de un dia. Idempotente en los dos sentidos."""
    if not await objetivo_repository.existe(usuario_id, objetivo_id):
        raise NoEncontrado("Ese objetivo ya no existe.")

    if hecho:
        await registro_repository.marcar(usuario_id, objetivo_id, fecha)
        # Corrige el `creado` si la marca es anterior: pasa cuando el objetivo
        # se creo de noche y el dia UTC iba adelantado. Sin esto, las metricas
        # del frontend calculan mal los dias de vida del objetivo.
        await objetivo_repository.retroceder_creado(usuario_id, objetivo_id, fecha)
    else:
        await registro_repository.desmarcar(usuario_id, objetivo_id, fecha)
