"""El ciclo de sesion completo, tal como lo hace `servicioApi.ts`."""


async def test_registro_devuelve_usuario_token_y_expira(api):
    respuesta = await api.post(
        "/auth/registro",
        json={"nombre": "Octavio", "email": "nuevo@ejemplo.com", "password": "contrasena-larga"},
    )
    assert respuesta.status_code == 201
    cuerpo = respuesta.json()
    assert cuerpo["usuario"]["email"] == "nuevo@ejemplo.com"
    assert cuerpo["token"]
    assert cuerpo["expira"]
    # El hash jamas puede salir en una respuesta.
    assert "password" not in str(cuerpo)


async def test_el_correo_repetido_da_409_con_campos(api, sesion):
    respuesta = await api.post(
        "/auth/registro",
        json={"nombre": "Otro", "email": "octavio@ejemplo.com", "password": "contrasena-larga"},
    )
    assert respuesta.status_code == 409
    error = respuesta.json()["error"]
    assert error["codigo"] == "correo_registrado"
    assert "email" in error["campos"]


async def test_la_contrasena_corta_da_400_con_campos(api):
    respuesta = await api.post(
        "/auth/registro",
        json={"nombre": "Octavio", "email": "corta@ejemplo.com", "password": "abc"},
    )
    assert respuesta.status_code == 400
    assert "password" in respuesta.json()["error"]["campos"]


async def test_acceso_correcto(api, sesion):
    respuesta = await api.post(
        "/auth/acceso",
        json={"email": "octavio@ejemplo.com", "password": "contrasena-larga"},
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["token"]


async def test_correo_inexistente_y_contrasena_mala_dan_el_mismo_error(api, sesion):
    """Distinguirlos le regalaria al atacante una lista de correos validos."""
    sin_cuenta = await api.post(
        "/auth/acceso", json={"email": "nadie@ejemplo.com", "password": "contrasena-larga"}
    )
    mala = await api.post(
        "/auth/acceso", json={"email": "octavio@ejemplo.com", "password": "otra-contrasena"}
    )
    assert sin_cuenta.status_code == mala.status_code == 401
    assert sin_cuenta.json() == mala.json()
    assert sin_cuenta.json()["error"]["codigo"] == "credenciales_invalidas"


async def test_el_correo_no_distingue_mayusculas(api, sesion):
    respuesta = await api.post(
        "/auth/acceso",
        json={"email": "OCTAVIO@Ejemplo.com", "password": "contrasena-larga"},
    )
    assert respuesta.status_code == 200


async def test_yo_devuelve_el_usuario_sin_envolver(api, sesion):
    """`servicioApi.sesionActual` hace get<Usuario>('/auth/yo') y espera el
    objeto directo, no { usuario: ... }."""
    respuesta = await api.get("/auth/yo", headers=sesion["cabeceras"])
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["email"] == "octavio@ejemplo.com"
    assert "usuario" not in cuerpo


async def test_sin_token_da_401(api):
    assert (await api.get("/auth/yo")).status_code == 401


async def test_con_token_basura_da_401(api):
    respuesta = await api.get("/auth/yo", headers={"Authorization": "Bearer no-es-un-token"})
    assert respuesta.status_code == 401


async def test_salir_invalida_el_token(api, sesion):
    """Un JWT no se puede borrar, asi que 'salir' tiene que significar algo:
    el jti queda en la lista negra y el token deja de valer."""
    salida = await api.post("/auth/salir", headers=sesion["cabeceras"])
    assert salida.status_code == 204
    assert salida.content == b""

    despues = await api.get("/auth/yo", headers=sesion["cabeceras"])
    assert despues.status_code == 401
