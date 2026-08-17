# Hansei — backend

API de Hansei: cuentas, objetivos, registros y bitácora. FastAPI + MongoDB.

Implementa el contrato de [`API.md`](../hansei-frontend/API.md) del repo del
frontend. Ese documento manda: si algo de aquí se desvía, se arregla aquí.

---

## Arrancar en local

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8080
```

Con `.env` en su sitio, en `http://localhost:8080/docs` está la documentación
interactiva.

Para conectar el frontend, en `hansei-frontend/.env.local`:

```
VITE_MODO_DATOS=api
VITE_API_URL=http://localhost:8080
```

Con `VITE_MODO_DATOS=local` la app vuelve a funcionar sin backend, contra
`localStorage`.

### Tests y lint

```bash
pytest -q
```

```bash
ruff check app && ruff format --check app
```

Los tests usan una Mongo en memoria: corren sin servicios y sin riesgo de
apuntar por accidente a una base real. Lo que esa base falsa **no** reproduce
son las transacciones y los índices únicos; donde eso importa, el test lo dice.

---

## Estructura

```
app/
  main.py          ensamblado, sin lógica
  core/            config, seguridad, errores, logging, dependencias
  api/endpoints/   las rutas, una por área
  controllers/     orquestación de casos de uso
  services/        la lógica de negocio
  repositories/    lo único que sabe que existe Mongo
  models/          domain (Mongo), schemas (pydantic), enums
  db/              conexión e índices
  middlewares/     request id, logging, rate limit, CORS, cabeceras
  utils/           fechas, respuestas, validadores
  tests/           unit e integration
docker/            Dockerfile y entrypoint
```

Dos decisiones de la estructura que conviene conocer antes de tocar nada:

**La autenticación no es un middleware.** Vive en
`core/dependencies.usuario_actual`, como dependencia de cada ruta. Un
middleware que autentica necesita una lista de rutas públicas, y esa lista se
desactualiza en cuanto alguien agrega un endpoint sin acordarse de ella. Con
dependencias, una ruta nueva nace privada si declara `UsuarioActual` y pública
si no. `middlewares/auth_middleware.py` solo pone cabeceras de seguridad.

**Ninguna ruta lleva el id del usuario.** Sale del token, y todos los filtros
de los repositorios lo llevan. Es lo que hace que no exista el camino por el
que un usuario lea datos de otro.

---

## Datos en Mongo

Cinco colecciones:

| Colección | Qué guarda | Índice único |
|---|---|---|
| `usuarios` | cuenta y hash argon2id | `email` |
| `objetivos` | un documento por objetivo | — |
| `registros` | **un documento por día marcado** | `(usuario, objetivo, fecha)` |
| `bitacora` | una nota por día | `(usuario, fecha)` |
| `sesiones_revocadas` | los `jti` de `/auth/salir`, con TTL | `jti` |

Los días sin marcar no existen: no se guarda `false`. Es lo que promete
`API.md` y lo que evita que la colección crezca con millones de negativos.

Los registros van en su propia colección y no como un array dentro del
objetivo: un array topa con el límite de 16 MB por documento y obliga a
reescribirlo entero en cada clic, mientras que un documento por marca deja el
sellado en un upsert de tamaño constante.

Los índices se aplican solos en el arranque (`db/migrations/indices.py`).
`create_index` es idempotente, así que un despliegue nuevo nunca corre contra
una base sin el índice único de correos.

---

## Las fechas, que es lo que más fácil se rompe

El frontend construye las claves `AAAA-MM-DD` con los getters locales del
navegador y nunca pasa por `toISOString()`. El backend hace lo único coherente
con eso: **guarda la cadena tal cual**, sin convertirla a `datetime` ni
normalizarla a UTC. Marcar un hábito a las 11 de la noche en México se queda en
el día de hoy.

De ahí salen dos consecuencias que están en el código con su porqué:

- **El límite de "fecha futura" es UTC+14**, no UTC. Ninguna petición trae el
  huso del usuario, y rechazar el día legítimo de alguien en Nueva Zelanda es
  peor que aceptar un día de más de quien manipule la petición a mano.
- **El `creado` de un objetivo nuevo es el día UTC**, y puede quedar un día
  adelantado para quien lo crea de noche en América. Se corrige solo: en cuanto
  llega una marca anterior a esa fecha, el `creado` retrocede.

---

## Endpoints

Todo exige `Authorization: Bearer <token>` salvo `/auth/registro`,
`/auth/acceso` y `/health`.

| Método | Ruta | Respuesta |
|---|---|---|
| POST | `/auth/registro` | 201 `{usuario, token, expira}` |
| POST | `/auth/acceso` | 200 igual |
| GET | `/auth/yo` | 200 el usuario **a secas** |
| POST | `/auth/salir` | 204 |
| GET | `/datos` | 200 todo el estado (acepta `?desde=AAAA-MM-DD`) |
| PUT | `/datos` | 200 el estado resultante |
| POST | `/objetivos` | 201 el objetivo |
| PATCH | `/objetivos/:id` | 200 el objetivo |
| DELETE | `/objetivos/:id` | 204 |
| PUT | `/objetivos/:id/registros/:fecha` | 204 |
| PUT | `/bitacora/:fecha` | 204 |
| GET | `/health`, `/health/listo` | 200 / 503 |

Los errores salen siempre con la forma que lee `src/datos/cliente.ts`:

```json
{ "error": { "codigo": "credenciales_invalidas", "mensaje": "...", "campos": {} } }
```

`mensaje` se pinta tal cual al usuario, así que va en español y es accionable.

### Sesión: token o cookie

Con `AUTH_COOKIES=false` (por defecto) el token viaja en el cuerpo y el
frontend lo manda en `Authorization`. Con `AUTH_COOKIES=true` viaja en una
cookie httpOnly y el cuerpo trae `token: null`; hay que poner además
`COOKIE_SECURE=true`, `COOKIE_SAMESITE=none` y los orígenes exactos en
`CORS_ORIGINS`, y en el frontend `VITE_AUTH_COOKIES=true`.

---

## Docker

```bash
docker build -f docker/Dockerfile -t hansei-backend .
```

```bash
docker run --rm -p 8080:8080 --env-file .env hansei-backend
```

Imagen en dos etapas: `argon2-cffi` y `uvloop` compilan extensiones en C, y sin
separar las etapas habría que dejar `gcc` en la imagen desplegada. Corre como
usuario sin privilegios.

El `.dockerignore` está en la raíz y no en `docker/`: Docker lo lee del raíz
del contexto de build, y ahí dentro no tendría efecto.

---

## Railway

`railway.json` ya apunta a `docker/Dockerfile` y al healthcheck. Lo único que
hay que hacer es cargar las variables del servicio: copia las claves de
[`.env.example`](.env.example) con los valores de
[`.env.production`](.env.production) como guía.

Tres que no se pueden dejar como en local:

- `JWT_SECRET` — genera uno nuevo; con el de desarrollo cualquiera que vea el
  repo puede firmar tokens válidos.
  ```bash
  python -c "import secrets; print(secrets.token_urlsafe(48))"
  ```
- `CORS_ORIGINS` — el dominio real del frontend. Si queda vacío, el navegador
  rechaza toda llamada.
- `DOCS_ENABLED=false` — `/docs` es un mapa completo de la API servido
  públicamente.

El puerto lo inyecta Railway en `PORT` y el entrypoint lo respeta.

En Atlas hay que permitir la salida de Railway en Network Access; si no, el
contenedor arranca, falla el ping y se reinicia en bucle.

### Sobre escalar

El entrypoint fija `--workers 1` a propósito: el rate limit lleva su contador
en memoria del proceso, así que varios workers multiplicarían el límite real.
Lo mismo pasa con varias réplicas: cada una lleva su propia cuenta. Para frenar
fuerza bruta contra `/auth/acceso` alcanza; si hace falta un límite exacto, el
reemplazo es Redis y solo cambia `middlewares/rate_limit_middleware.py`.

---

## Lo que el backend no hace

Rachas, consistencia a 30 días, totales y el ajuste semanal se calculan en el
cliente (`src/dominio/metricas.ts`), y así se quedan. Si algún día hacen falta
en el servidor —para notificaciones o resúmenes por correo— ese archivo se
porta casi tal cual y las reglas ya están documentadas ahí.
