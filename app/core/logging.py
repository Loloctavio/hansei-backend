"""logging.py — registro estructurado.

Railway captura stdout, asi que en produccion se escribe JSON en una linea por
evento y sus filtros funcionan. En local se usa texto plano, que es lo que uno
quiere leer mientras desarrolla.
"""

import logging
import sys
from contextvars import ContextVar

from pythonjsonlogger import jsonlogger

from app.core.config import config

# El id de peticion lo pone el middleware y lo recogen todos los logs de esa
# peticion sin tener que pasarlo de funcion en funcion.
id_peticion: ContextVar[str] = ContextVar("id_peticion", default="-")


class _FiltroIdPeticion(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = id_peticion.get()
        return True


def configurar_logging() -> None:
    nivel = getattr(logging, config.log_level.upper(), logging.INFO)

    manejador = logging.StreamHandler(sys.stdout)
    manejador.addFilter(_FiltroIdPeticion())

    if config.log_format.lower() == "json":
        manejador.setFormatter(
            jsonlogger.JsonFormatter(
                "%(asctime)s %(levelname)s %(name)s %(request_id)s %(message)s",
                rename_fields={"levelname": "nivel", "asctime": "hora", "name": "origen"},
            )
        )
    else:
        manejador.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)-8s [%(request_id)s] %(name)s: %(message)s")
        )

    raiz = logging.getLogger()
    raiz.handlers.clear()
    raiz.addHandler(manejador)
    raiz.setLevel(nivel)

    # uvicorn trae sus propios handlers duplicados; se apagan para no ver cada
    # linea dos veces.
    for nombre in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        log = logging.getLogger(nombre)
        log.handlers.clear()
        log.propagate = True

    logging.getLogger("pymongo").setLevel(logging.WARNING)


def obtener_logger(nombre: str) -> logging.Logger:
    return logging.getLogger(nombre)
