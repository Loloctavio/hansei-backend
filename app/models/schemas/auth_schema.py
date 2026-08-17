"""auth_schema.py — la forma de lo que entra y sale en /auth.

Espejo de `src/tipos/auth.ts`. La contrasena no se valida aqui mas alla del
largo bruto: la politica vive en `core/security.validar_password` para que el
error salga con `campos` y el formulario lo pinte debajo del input.
"""

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegistroEntrada(BaseModel):
    model_config = ConfigDict(extra="ignore")

    nombre: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)


class AccesoEntrada(BaseModel):
    model_config = ConfigDict(extra="ignore")

    email: EmailStr
    password: str = Field(min_length=1, max_length=256)


class UsuarioSalida(BaseModel):
    id: str
    nombre: str
    email: str
    creado: str | None = None


class SesionSalida(BaseModel):
    """Lo que leen `servicioApi.registrar` e `iniciarSesion`.

    `token` viaja en null cuando AUTH_COOKIES=true: en ese modo la sesion va en
    una cookie httpOnly y el cliente no tiene nada que guardar.
    """

    usuario: UsuarioSalida
    token: str | None = None
    expira: str | None = None
