"""response_utils.py — como se le habla al frontend.

`repositorioApi.ts` usa lo que devuelve el servidor, no lo que mando. Estas
funciones son el unico sitio donde un documento de Mongo se convierte en el
JSON que consume la interfaz, asi que si el nombre de un campo cambia, cambia
aqui y no en cada endpoint.
"""

from typing import Any

from fastapi import Response, status

from app.utils.datetime_utils import a_iso

# El frontend usa camelCase (`pasoMinimo`); Mongo guarda snake_case
# (`paso_minimo`). La traduccion vive aqui y en los schemas, en ningun otro
# lado.
_OBJETIVO_SALIDA = {
    "nombre": "nombre",
    "categoria": "categoria",
    "paso_minimo": "pasoMinimo",
    "frecuencia": "frecuencia",
    "creado": "creado",
    "archivado": "archivado",
}


def objetivo_a_json(doc: dict[str, Any]) -> dict[str, Any]:
    salida: dict[str, Any] = {"id": str(doc["_id"])}
    for interno, externo in _OBJETIVO_SALIDA.items():
        salida[externo] = doc.get(interno)
    salida["archivado"] = bool(doc.get("archivado", False))
    return salida


def usuario_a_json(doc: dict[str, Any]) -> dict[str, Any]:
    """Sin `password_hash`, obviamente. Es el unico sitio que construye el
    objeto usuario, para que ese campo no se escape nunca por descuido."""
    return {
        "id": str(doc["_id"]),
        "nombre": doc.get("nombre", ""),
        "email": doc.get("email", ""),
        "creado": a_iso(doc.get("creado")),
    }


def sin_contenido() -> Response:
    """204 de verdad, sin cuerpo. FastAPI mandaria `null` si se devolviera None
    con un response_model, y el cliente hace res.text() antes de parsear."""
    return Response(status_code=status.HTTP_204_NO_CONTENT)
