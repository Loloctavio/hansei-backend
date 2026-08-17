"""bitacora_schema.py — la nota de un dia.

Los dos campos aceptan cadena vacia a proposito: si los dos llegan vacios se
borra la nota del dia en vez de guardar una en blanco, que es lo que pide
API.md.
"""

from pydantic import BaseModel, ConfigDict, Field


class NotaEntrada(BaseModel):
    model_config = ConfigDict(extra="ignore")

    mejora: str = Field(default="", max_length=2000)
    obstaculo: str = Field(default="", max_length=2000)

    @property
    def vacia(self) -> bool:
        return not self.mejora.strip() and not self.obstaculo.strip()
