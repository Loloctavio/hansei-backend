"""GET /datos, PUT /datos y la bitacora."""

from datetime import UTC, datetime, timedelta

HOY = datetime.now(UTC).date().isoformat()
AYER = (datetime.now(UTC).date() - timedelta(days=1)).isoformat()


async def test_datos_vacios_tienen_la_forma_completa(api, sesion):
    respuesta = await api.get("/datos", headers=sesion["cabeceras"])
    assert respuesta.status_code == 200
    assert respuesta.json() == {"version": 1, "objetivos": [], "registros": {}, "bitacora": {}}


async def test_la_nota_se_guarda_y_vuelve(api, sesion):
    respuesta = await api.put(
        f"/bitacora/{HOY}",
        json={"mejora": "Lei dos paginas", "obstaculo": "Sueno"},
        headers=sesion["cabeceras"],
    )
    assert respuesta.status_code == 204

    datos = (await api.get("/datos", headers=sesion["cabeceras"])).json()
    assert datos["bitacora"][HOY] == {"mejora": "Lei dos paginas", "obstaculo": "Sueno"}


async def test_una_nota_vacia_borra_la_del_dia(api, sesion):
    """Guardar una nota en blanco dejaria el dia en la bitacora sin nada
    dentro. El frontend manda los dos campos vacios para que desaparezca."""
    await api.put(
        f"/bitacora/{HOY}",
        json={"mejora": "algo", "obstaculo": ""},
        headers=sesion["cabeceras"],
    )
    await api.put(
        f"/bitacora/{HOY}", json={"mejora": "", "obstaculo": ""}, headers=sesion["cabeceras"]
    )

    datos = (await api.get("/datos", headers=sesion["cabeceras"])).json()
    assert HOY not in datos["bitacora"]


async def test_importar_reemplaza_todo_y_reasigna_ids(api, sesion):
    """Los ids de un export local ('o1a2b3c4') no son ObjectId. Se reasignan y
    la respuesta trae la verdad, que es lo que el frontend adopta."""
    # Algo previo que la importacion tiene que borrar.
    previo = await api.post(
        "/objetivos",
        json={
            "nombre": "Se va a borrar",
            "categoria": "salud",
            "pasoMinimo": "x",
            "frecuencia": 3,
        },
        headers=sesion["cabeceras"],
    )
    assert previo.status_code == 201

    archivo = {
        "version": 1,
        "objetivos": [
            {
                "id": "o1a2b3c4",
                "nombre": "Correr",
                "categoria": "salud",
                "pasoMinimo": "Ponerme los tenis",
                "frecuencia": 3,
                "creado": "2026-06-01",
                "archivado": False,
            }
        ],
        "registros": {"o1a2b3c4": {AYER: True, HOY: True}},
        "bitacora": {HOY: {"mejora": "Sali a correr", "obstaculo": "Lluvia"}},
    }

    respuesta = await api.put("/datos", json=archivo, headers=sesion["cabeceras"])
    assert respuesta.status_code == 200
    datos = respuesta.json()

    assert len(datos["objetivos"]) == 1
    nuevo = datos["objetivos"][0]
    assert nuevo["nombre"] == "Correr"
    assert nuevo["id"] != "o1a2b3c4"
    assert datos["registros"][nuevo["id"]] == {AYER: True, HOY: True}
    assert datos["bitacora"][HOY]["mejora"] == "Sali a correr"


async def test_importar_descarta_marcas_de_objetivos_que_no_vienen(api, sesion):
    archivo = {
        "version": 1,
        "objetivos": [],
        "registros": {"o_huerfano": {HOY: True}},
        "bitacora": {},
    }
    respuesta = await api.put("/datos", json=archivo, headers=sesion["cabeceras"])
    assert respuesta.status_code == 200
    assert respuesta.json()["registros"] == {}


async def test_importar_con_una_fecha_invalida_no_escribe_nada(api, sesion):
    """La validacion completa va antes de la primera escritura: la importacion
    borra el historial, y fallar a la mitad dejaria al usuario sin datos."""
    creado = await api.post(
        "/objetivos",
        json={"nombre": "No se toca", "categoria": "salud", "pasoMinimo": "x", "frecuencia": 3},
        headers=sesion["cabeceras"],
    )
    assert creado.status_code == 201

    archivo = {
        "version": 1,
        "objetivos": [
            {
                "id": "o1",
                "nombre": "Correr",
                "categoria": "salud",
                "pasoMinimo": "x",
                "frecuencia": 3,
            }
        ],
        "registros": {"o1": {"17-08-2026": True}},
        "bitacora": {},
    }

    respuesta = await api.put("/datos", json=archivo, headers=sesion["cabeceras"])
    assert respuesta.status_code == 400

    datos = (await api.get("/datos", headers=sesion["cabeceras"])).json()
    assert len(datos["objetivos"]) == 1
    assert datos["objetivos"][0]["nombre"] == "No se toca"


async def test_importar_ignora_los_dias_en_false(api, sesion):
    """Solo se guardan los dias marcados. Un `false` en el archivo no crea un
    registro; es la ausencia de marca."""
    archivo = {
        "version": 1,
        "objetivos": [
            {
                "id": "o1",
                "nombre": "Correr",
                "categoria": "salud",
                "pasoMinimo": "x",
                "frecuencia": 3,
            }
        ],
        "registros": {"o1": {AYER: False, HOY: True}},
        "bitacora": {},
    }
    datos = (await api.put("/datos", json=archivo, headers=sesion["cabeceras"])).json()
    marcas = datos["registros"][datos["objetivos"][0]["id"]]
    assert marcas == {HOY: True}


async def test_desde_recorta_marcas_pero_no_objetivos(api, sesion):
    """La paginacion prevista en API.md. Un objetivo viejo sin marcas recientes
    tiene que seguir en la lista."""
    objetivo = (
        await api.post(
            "/objetivos",
            json={"nombre": "Correr", "categoria": "salud", "pasoMinimo": "x", "frecuencia": 3},
            headers=sesion["cabeceras"],
        )
    ).json()
    await api.put(
        f"/objetivos/{objetivo['id']}/registros/{AYER}",
        json={"hecho": True},
        headers=sesion["cabeceras"],
    )

    datos = (await api.get(f"/datos?desde={HOY}", headers=sesion["cabeceras"])).json()
    assert len(datos["objetivos"]) == 1
    assert datos["registros"] == {}


async def test_todo_lo_de_datos_exige_token(api):
    assert (await api.get("/datos")).status_code == 401
    assert (await api.put("/datos", json={"version": 1})).status_code == 401
    nota = await api.put(f"/bitacora/{HOY}", json={"mejora": "", "obstaculo": ""})
    assert nota.status_code == 401
