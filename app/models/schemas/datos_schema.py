"""datos_schema.py — el estado completo del usuario.

Es lo que devuelve GET /datos y lo que recibe PUT /datos (la importacion).
`PUT /datos` es destructivo, asi que la validacion de aqui es la unica barrera
entre un archivo cualquiera y el borrado del historial: se valida la forma
entera antes de escribir una sola linea.
"""

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums.categorias import VERSION_DATOS, Categoria
from app.models.schemas.bitacora_schema import NotaEntrada
from app.models.schemas.objetivo_schema import Frecuencia, ObjetivoSalida


class ObjetivoImportado(BaseModel):
    """Un objetivo del archivo exportado.

    El `id` llega del archivo y se acepta como llave para cruzarlo con
    `registros`, pero no se respeta al guardar: los ids de un export local
    (`o1a2b3c4`) no son ObjectId y mezclar dos formatos en la misma coleccion
    es una fuente segura de bugs. Se reasignan y la respuesta devuelve la
    verdad, que es lo que el frontend usa.
    """

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    id: str = Field(min_length=1, max_length=64)
    nombre: str = Field(min_length=1, max_length=120)
    categoria: Categoria
    paso_minimo: str = Field(alias="pasoMinimo", default="", max_length=240)
    frecuencia: Frecuencia = 7
    creado: str | None = None
    archivado: bool = False


class DatosEntrada(BaseModel):
    model_config = ConfigDict(extra="ignore")

    version: int = VERSION_DATOS
    objetivos: list[ObjetivoImportado] = Field(default_factory=list)
    # { objetivoId: { 'AAAA-MM-DD': true } }. Las fechas se validan una a una
    # en el servicio, porque aqui un dict[str, ...] no comprueba el formato de
    # la llave y un error de pydantic sobre 40 000 llaves no le sirve a nadie.
    registros: dict[str, dict[str, bool]] = Field(default_factory=dict)
    bitacora: dict[str, NotaEntrada] = Field(default_factory=dict)


class DatosSalida(BaseModel):
    version: int = VERSION_DATOS
    objetivos: list[ObjetivoSalida] = Field(default_factory=list)
    registros: dict[str, dict[str, bool]] = Field(default_factory=dict)
    bitacora: dict[str, NotaEntrada] = Field(default_factory=dict)
