"""objetivo_schema.py — objetivos que entran y salen.

El frontend habla camelCase (`pasoMinimo`) y Mongo guarda snake_case
(`paso_minimo`). Se declara el alias una vez y pydantic hace la traduccion en
las dos direcciones.
"""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums.categorias import Categoria

Frecuencia = Annotated[int, Field(ge=1, le=7)]


class ObjetivoEntrada(BaseModel):
    """Cuerpo de POST /objetivos. El id y el `creado` los pone el servidor."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    nombre: str = Field(min_length=1, max_length=120)
    categoria: Categoria
    paso_minimo: str = Field(alias="pasoMinimo", min_length=1, max_length=240)
    frecuencia: Frecuencia


class ObjetivoCambios(BaseModel):
    """Cuerpo de PATCH /objetivos/:id.

    Todo opcional: es una actualizacion parcial y archivar es este mismo
    endpoint con `{"archivado": true}`. Se distingue "no lo mandaron" de
    "lo mandaron en null" con `exclude_unset` al volcarlo.
    """

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    nombre: str | None = Field(default=None, min_length=1, max_length=120)
    categoria: Categoria | None = None
    paso_minimo: str | None = Field(default=None, alias="pasoMinimo", min_length=1, max_length=240)
    frecuencia: Frecuencia | None = None
    archivado: bool | None = None


class ObjetivoSalida(BaseModel):
    id: str
    nombre: str
    categoria: Categoria
    pasoMinimo: str  # noqa: N815 - el contrato del frontend manda
    frecuencia: int
    creado: str
    archivado: bool


class MarcaEntrada(BaseModel):
    """Cuerpo de PUT /objetivos/:id/registros/:fecha."""

    model_config = ConfigDict(extra="ignore")

    hecho: bool
