"""El formato de error, que es contrato tanto como las rutas.

`src/datos/cliente.ts` lee `error.mensaje`, `error.codigo` y `error.campos`. Si
alguna respuesta >= 400 se sale de esa forma, el usuario ve el mensaje generico
por codigo HTTP en vez del real.
"""


async def test_toda_respuesta_de_error_trae_codigo_y_mensaje(api):
    respuesta = await api.get("/auth/yo")
    assert respuesta.status_code == 401
    error = respuesta.json()["error"]
    assert isinstance(error["codigo"], str) and error["codigo"]
    assert isinstance(error["mensaje"], str) and error["mensaje"]


async def test_una_ruta_inexistente_tambien_respeta_el_formato(api):
    """Starlette responde {"detail": "Not Found"} por su cuenta. El manejador
    de HTTPException esta para que eso no llegue nunca al cliente."""
    respuesta = await api.get("/no-existe")
    assert respuesta.status_code == 404
    assert respuesta.json()["error"]["codigo"] == "no_encontrado"


async def test_un_cuerpo_invalido_da_campos_en_espanol(api):
    respuesta = await api.post("/auth/registro", json={"email": "no-es-un-correo"})
    assert respuesta.status_code == 400
    error = respuesta.json()["error"]
    assert "campos" in error
    assert "nombre" in error["campos"]


async def test_health_responde_sin_token(api):
    respuesta = await api.get("/health")
    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "ok"


async def test_las_cabeceras_de_seguridad_estan_puestas(api):
    respuesta = await api.get("/health")
    assert respuesta.headers["X-Content-Type-Options"] == "nosniff"
    assert respuesta.headers["Cache-Control"] == "no-store"
    assert respuesta.headers["X-Request-ID"]
