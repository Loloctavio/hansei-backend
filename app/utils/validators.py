"""validators.py — comprobaciones compartidas."""

from bson import ObjectId
from bson.errors import InvalidId

from app.core.exceptions import DatosInvalidos, NoEncontrado
from app.utils.datetime_utils import es_clave_fecha, es_futura

LARGO_NOMBRE = 120
LARGO_PASO = 240
LARGO_NOTA = 2000


def id_objeto(valor: str, que: str = "recurso") -> ObjectId:
    """Convierte un id de la URL en ObjectId.

    Un id con forma invalida se responde como 404 y no como 400: para el
    usuario, un objetivo que no le pertenece y uno que nunca existio son la
    misma cosa, y distinguirlos confirma que ese id existe en otra cuenta.
    """
    try:
        return ObjectId(valor)
    except (InvalidId, TypeError):
        raise NoEncontrado(f"Ese {que} ya no existe.") from None


def clave_fecha(valor: str, permitir_futuro: bool = False) -> str:
    if not es_clave_fecha(valor):
        raise DatosInvalidos(
            "La fecha no tiene el formato correcto.",
            {"fecha": "Usa el formato AAAA-MM-DD."},
        )
    if not permitir_futuro and es_futura(valor):
        raise DatosInvalidos(
            "No puedes marcar un dia que todavia no llega.",
            {"fecha": "Elige hoy o un dia anterior."},
        )
    return valor


def texto_limpio(
    valor: str, largo: int, campo: str, etiqueta: str, obligatorio: bool = True
) -> str:
    limpio = (valor or "").strip()
    if obligatorio and not limpio:
        raise DatosInvalidos(f"Falta {etiqueta}.", {campo: f"Escribe {etiqueta}."})
    if len(limpio) > largo:
        raise DatosInvalidos(
            f"{etiqueta.capitalize()} es demasiado largo.",
            {campo: f"Usa como maximo {largo} caracteres."},
        )
    return limpio
