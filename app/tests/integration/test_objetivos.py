"""Objetivos y marcas: el nucleo de la app."""

from datetime import UTC, datetime, timedelta

HOY = datetime.now(UTC).date().isoformat()
AYER = (datetime.now(UTC).date() - timedelta(days=1)).isoformat()


async def crear_objetivo(api, cabeceras, **cambios):
    cuerpo = {
        "nombre": "Leer literatura tecnica",
        "categoria": "aprendizaje",
        "pasoMinimo": "Abrir el paper y leer un parrafo",
        "frecuencia": 7,
    }
    cuerpo.update(cambios)
    respuesta = await api.post("/objetivos", json=cuerpo, headers=cabeceras)
    return respuesta


async def test_crear_devuelve_el_objetivo_con_id_y_creado(api, sesion):
    respuesta = await crear_objetivo(api, sesion["cabeceras"])
    assert respuesta.status_code == 201
    objetivo = respuesta.json()
    assert objetivo["id"]
    assert objetivo["creado"]
    assert objetivo["archivado"] is False
    # camelCase, como espera el frontend.
    assert objetivo["pasoMinimo"] == "Abrir el paper y leer un parrafo"


async def test_una_categoria_inventada_da_400(api, sesion):
    respuesta = await crear_objetivo(api, sesion["cabeceras"], categoria="ocio")
    assert respuesta.status_code == 400
    assert "categoria" in respuesta.json()["error"]["campos"]


async def test_una_frecuencia_fuera_de_rango_da_400(api, sesion):
    assert (await crear_objetivo(api, sesion["cabeceras"], frecuencia=9)).status_code == 400
    assert (await crear_objetivo(api, sesion["cabeceras"], frecuencia=0)).status_code == 400


async def test_patch_parcial_no_borra_lo_que_no_mando(api, sesion):
    """Archivar es un PATCH con solo {archivado: true}. Si el servicio no
    distinguiera 'no lo mandaron' de 'lo mandaron vacio', esto borraria el
    nombre del objetivo."""
    creado = (await crear_objetivo(api, sesion["cabeceras"])).json()

    respuesta = await api.patch(
        f"/objetivos/{creado['id']}", json={"archivado": True}, headers=sesion["cabeceras"]
    )
    assert respuesta.status_code == 200
    actualizado = respuesta.json()
    assert actualizado["archivado"] is True
    assert actualizado["nombre"] == creado["nombre"]
    assert actualizado["pasoMinimo"] == creado["pasoMinimo"]


async def test_patch_de_un_id_ajeno_da_404(api, sesion):
    respuesta = await api.patch(
        "/objetivos/507f1f77bcf86cd799439011",
        json={"archivado": True},
        headers=sesion["cabeceras"],
    )
    assert respuesta.status_code == 404


async def test_patch_de_un_id_con_forma_invalida_tambien_da_404(api, sesion):
    """404 y no 400: para el usuario, un objetivo ajeno y uno inexistente son
    lo mismo, y distinguirlos confirma que ese id existe en otra cuenta."""
    respuesta = await api.patch(
        "/objetivos/no-es-un-object-id", json={"archivado": True}, headers=sesion["cabeceras"]
    )
    assert respuesta.status_code == 404


async def test_marcar_es_idempotente(api, sesion):
    """Dos clics rapidos o un reintento de red no pueden dejar dos marcas."""
    objetivo = (await crear_objetivo(api, sesion["cabeceras"])).json()
    ruta = f"/objetivos/{objetivo['id']}/registros/{HOY}"

    for _ in range(3):
        respuesta = await api.put(ruta, json={"hecho": True}, headers=sesion["cabeceras"])
        assert respuesta.status_code == 204

    datos = (await api.get("/datos", headers=sesion["cabeceras"])).json()
    assert datos["registros"][objetivo["id"]] == {HOY: True}


async def test_desmarcar_un_dia_sin_marca_no_es_error(api, sesion):
    objetivo = (await crear_objetivo(api, sesion["cabeceras"])).json()
    respuesta = await api.put(
        f"/objetivos/{objetivo['id']}/registros/{AYER}",
        json={"hecho": False},
        headers=sesion["cabeceras"],
    )
    assert respuesta.status_code == 204


async def test_desmarcar_quita_la_marca(api, sesion):
    objetivo = (await crear_objetivo(api, sesion["cabeceras"])).json()
    ruta = f"/objetivos/{objetivo['id']}/registros/{HOY}"

    await api.put(ruta, json={"hecho": True}, headers=sesion["cabeceras"])
    await api.put(ruta, json={"hecho": False}, headers=sesion["cabeceras"])

    datos = (await api.get("/datos", headers=sesion["cabeceras"])).json()
    # El objetivo sin marcas no aparece en `registros`: solo se guardan los
    # dias marcados.
    assert datos["registros"].get(objetivo["id"], {}) == {}


async def test_una_fecha_futura_se_rechaza(api, sesion):
    objetivo = (await crear_objetivo(api, sesion["cabeceras"])).json()
    lejano = (datetime.now(UTC).date() + timedelta(days=30)).isoformat()
    respuesta = await api.put(
        f"/objetivos/{objetivo['id']}/registros/{lejano}",
        json={"hecho": True},
        headers=sesion["cabeceras"],
    )
    assert respuesta.status_code == 400


async def test_una_fecha_mal_formada_se_rechaza(api, sesion):
    objetivo = (await crear_objetivo(api, sesion["cabeceras"])).json()
    respuesta = await api.put(
        f"/objetivos/{objetivo['id']}/registros/17-08-2026",
        json={"hecho": True},
        headers=sesion["cabeceras"],
    )
    assert respuesta.status_code == 400
    assert "fecha" in respuesta.json()["error"]["campos"]


async def test_borrar_se_lleva_las_marcas(api, sesion):
    objetivo = (await crear_objetivo(api, sesion["cabeceras"])).json()
    await api.put(
        f"/objetivos/{objetivo['id']}/registros/{HOY}",
        json={"hecho": True},
        headers=sesion["cabeceras"],
    )

    respuesta = await api.delete(f"/objetivos/{objetivo['id']}", headers=sesion["cabeceras"])
    assert respuesta.status_code == 204

    datos = (await api.get("/datos", headers=sesion["cabeceras"])).json()
    assert datos["objetivos"] == []
    assert datos["registros"] == {}


async def test_un_usuario_no_ve_los_objetivos_de_otro(api, sesion):
    """Ninguna ruta lleva el id del usuario: sale del token. Esta es la prueba
    de que ese filtro esta en todas las consultas."""
    await crear_objetivo(api, sesion["cabeceras"])

    otro = await api.post(
        "/auth/registro",
        json={"nombre": "Otra", "email": "otra@ejemplo.com", "password": "contrasena-larga"},
    )
    cabeceras_otro = {"Authorization": f"Bearer {otro.json()['token']}"}

    datos = (await api.get("/datos", headers=cabeceras_otro)).json()
    assert datos["objetivos"] == []
