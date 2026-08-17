"""conftest.py — el andamio de los tests.

Se usa una Mongo en memoria (mongomock-motor) en vez de una real. La ventaja no
es solo la velocidad: los tests corren en CI sin servicios y nadie se arriesga
a apuntarlos por accidente a la base de produccion.

Lo que esa base falsa no cubre —transacciones e indices unicos— se dice
explicitamente en los tests que dependen de ello, para no dar por probado algo
que aqui no se ejecuta.
"""

import os

os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("JWT_SECRET", "secreto-solo-para-tests-con-largo-suficiente-32")
os.environ.setdefault("MONGO_DB", "hansei_test")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")
os.environ.setdefault("LOG_LEVEL", "warning")

import pytest  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from mongomock_motor import AsyncMongoMockClient  # noqa: E402

from app.db import mongodb  # noqa: E402
from app.main import crear_app  # noqa: E402


@pytest.fixture
def base():
    cliente = AsyncMongoMockClient()
    falsa = cliente["hansei_test"]
    mongodb.fijar_base(falsa)
    yield falsa
    mongodb.fijar_base(None)


@pytest.fixture
async def api(base):
    """Cliente HTTP contra la app, sin lifespan.

    El lifespan se salta a proposito: conectaria a la Mongo de verdad y
    aplicaria indices que la base falsa no soporta. La base ya viene inyectada
    por la fixture `base`.
    """
    app = crear_app()
    transporte = ASGITransport(app=app)
    async with AsyncClient(transport=transporte, base_url="http://test") as cliente:
        yield cliente


@pytest.fixture
async def sesion(api):
    """Una cuenta creada y su cabecera de autorizacion lista."""
    respuesta = await api.post(
        "/auth/registro",
        json={"nombre": "Octavio", "email": "octavio@ejemplo.com", "password": "contrasena-larga"},
    )
    assert respuesta.status_code == 201, respuesta.text
    cuerpo = respuesta.json()
    return {
        "usuario": cuerpo["usuario"],
        "cabeceras": {"Authorization": f"Bearer {cuerpo['token']}"},
    }
