"""objetivo.py — objetivos, marcas y notas tal como viven en Mongo.

Tres colecciones, no una:

- `objetivos`: un documento por objetivo.
- `registros`: un documento por dia marcado. Se guardan **solo los dias
  marcados**; un dia sin marca no existe. Es lo mismo que promete API.md y lo
  que evita que la coleccion crezca con millones de `false`.
- `bitacora`: un documento por dia con nota.

La alternativa —meter los registros como un array dentro del objetivo— topa
con el limite de 16 MB por documento y obliga a reescribirlo entero en cada
clic. Un documento por marca deja el sellado en un upsert de tamano constante.
"""

from dataclasses import dataclass

COLECCION_OBJETIVOS = "objetivos"
COLECCION_REGISTROS = "registros"
COLECCION_BITACORA = "bitacora"


@dataclass
class Objetivo:
    usuario_id: object
    nombre: str
    categoria: str
    paso_minimo: str
    frecuencia: int
    creado: str  # 'AAAA-MM-DD', el dia local del usuario
    archivado: bool = False

    def a_documento(self) -> dict:
        return {
            "usuario_id": self.usuario_id,
            "nombre": self.nombre,
            "categoria": self.categoria,
            "paso_minimo": self.paso_minimo,
            "frecuencia": self.frecuencia,
            "creado": self.creado,
            "archivado": self.archivado,
        }


@dataclass
class Registro:
    usuario_id: object
    objetivo_id: object
    fecha: str

    def a_documento(self) -> dict:
        return {
            "usuario_id": self.usuario_id,
            "objetivo_id": self.objetivo_id,
            "fecha": self.fecha,
        }


@dataclass
class Nota:
    usuario_id: object
    fecha: str
    mejora: str
    obstaculo: str

    def a_documento(self) -> dict:
        return {
            "usuario_id": self.usuario_id,
            "fecha": self.fecha,
            "mejora": self.mejora,
            "obstaculo": self.obstaculo,
        }
