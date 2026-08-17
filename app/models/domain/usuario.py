"""usuario.py — la entidad tal como vive en Mongo.

Coleccion `usuarios`. `password_hash` nunca sale de la capa de repositorio y
servicio: el JSON lo construye `response_utils.usuario_a_json`.
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime

COLECCION = "usuarios"


@dataclass
class Usuario:
    email: str
    nombre: str
    password_hash: str
    creado: datetime = field(default_factory=lambda: datetime.now(UTC))
    id: str | None = None

    def a_documento(self) -> dict:
        return {
            "email": self.email,
            "nombre": self.nombre,
            "password_hash": self.password_hash,
            "creado": self.creado,
        }
