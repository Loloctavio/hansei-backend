"""datetime_utils.py — fechas de dia, sin desfases UTC.

Es el punto mas facil de romper de toda la API. El frontend construye las
claves 'AAAA-MM-DD' con los getters locales del navegador (`src/lib/fechas.ts`)
y nunca pasa por toISOString(). El backend hace lo unico coherente con eso:
guardar la cadena tal cual, sin convertirla a datetime ni normalizarla a UTC.
Marcar un habito a las 11 de la noche en Mexico se queda en el dia de hoy.
"""

import re
from datetime import UTC, date, datetime, timedelta

from app.core.config import config

PATRON_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def es_clave_fecha(valor: object) -> bool:
    """True si es una cadena 'AAAA-MM-DD' que ademas existe en el calendario.
    El patron por si solo dejaria pasar 2026-02-31."""
    if not isinstance(valor, str) or not PATRON_FECHA.match(valor):
        return False
    try:
        date.fromisoformat(valor)
    except ValueError:
        return False
    return True


def tope_de_hoy() -> date:
    """El dia mas alto que se acepta como 'no futuro'.

    Ninguna peticion trae el huso del usuario, asi que se usa el maximo desfase
    que existe en el mundo (UTC+14). Es holgado a proposito: rechazar el dia de
    alguien en Nueva Zelanda por un problema de husos es peor que aceptar un
    dia de mas de alguien que manipule la peticion a mano.
    """
    return (datetime.now(UTC) + timedelta(hours=config.max_desfase_horas)).date()


def es_futura(clave: str) -> bool:
    return date.fromisoformat(clave) > tope_de_hoy()


def hoy_utc() -> str:
    return datetime.now(UTC).date().isoformat()


def ahora_iso() -> str:
    """ISO 8601 con huso, que es lo que API.md pide para `creado` y `expira`."""
    return datetime.now(UTC).isoformat()


def a_iso(momento: datetime | None) -> str | None:
    if momento is None:
        return None
    if momento.tzinfo is None:
        momento = momento.replace(tzinfo=UTC)
    return momento.isoformat()
