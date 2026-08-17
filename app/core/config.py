"""config.py — un solo lugar donde se leen las variables de entorno.

Ningun otro modulo toca os.environ. Igual que en el frontend: el dia que
cambie el nombre de una variable, se ajusta aqui y en ningun otro sitio.
"""

from functools import lru_cache
from urllib.parse import quote_plus, urlsplit, urlunsplit

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Configuracion(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---------- aplicacion ----------
    app_name: str = "Hansei"
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8080
    docs_enabled: bool = True

    # ---------- registro ----------
    log_level: str = "info"
    log_format: str = "json"

    # ---------- mongo ----------
    mongo_uri: str = "mongodb://localhost:27017"
    mongo_user: str = ""
    mongo_password: str = ""
    mongo_db: str = "hansei"
    mongo_timeout_ms: int = 5000

    # ---------- sesion ----------
    jwt_secret: str = "cambia-esto-en-produccion"
    jwt_algorithm: str = "HS256"
    jwt_issuer: str = "hansei-backend"
    jwt_audience: str = "hansei-frontend"
    jwt_expires_min: int = 43200  # 30 dias, lo que promete API.md en `expira`

    auth_cookies: bool = False
    cookie_name: str = "hansei_sesion"
    cookie_domain: str = ""
    cookie_secure: bool = False
    cookie_samesite: str = "lax"

    password_min_length: int = 8

    # ---------- cors ----------
    cors_origins: str = "http://localhost:5173"

    # ---------- limites ----------
    rate_limit_enabled: bool = True
    rate_limit_requests: int = 120
    rate_limit_window_sec: int = 60
    rate_limit_auth_requests: int = 10
    rate_limit_auth_window_sec: int = 60
    max_request_bytes: int = 2_097_152
    import_max_objetivos: int = 500
    import_max_registros: int = 200_000
    import_max_notas: int = 20_000

    # ---------- fechas ----------
    # Ninguna peticion trae el huso del usuario, asi que el limite de "fecha
    # futura" se afloja hasta el maximo desfase que existe (UTC+14). Sin esto,
    # marcar el habito a las 11 de la noche en Kiritimati daria 400.
    max_desfase_horas: int = 14

    @field_validator("cookie_samesite")
    @classmethod
    def _samesite_valido(cls, v: str) -> str:
        v = v.lower().strip()
        if v not in {"lax", "strict", "none"}:
            raise ValueError("cookie_samesite debe ser lax, strict o none")
        return v

    @property
    def es_produccion(self) -> bool:
        return self.app_env.lower() in {"production", "produccion", "prod"}

    @property
    def origenes_cors(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]

    @property
    def uri_mongo(self) -> str:
        """La URI con las credenciales ya inyectadas y escapadas.

        Se aceptan las dos formas que usa Atlas: la URI completa con usuario y
        contrasena dentro, o la URI limpia mas MONGO_USER/MONGO_PASSWORD por
        separado. En el segundo caso hay que escapar la contrasena: Atlas las
        genera con caracteres que rompen la URI si van en crudo.
        """
        if not self.mongo_user or "@" in urlsplit(self.mongo_uri).netloc:
            return self.mongo_uri

        partes = urlsplit(self.mongo_uri)
        credenciales = quote_plus(self.mongo_user)
        if self.mongo_password:
            credenciales += f":{quote_plus(self.mongo_password)}"
        return urlunsplit(partes._replace(netloc=f"{credenciales}@{partes.netloc}"))


@lru_cache
def obtener_config() -> Configuracion:
    return Configuracion()


config = obtener_config()

__all__ = ["Configuracion", "config", "obtener_config"]
