# Imagen en dos etapas: las dependencias se compilan en `constructor` y solo el
# resultado pasa a la imagen final. argon2-cffi y uvloop traen extensiones en C,
# asi que sin esto habria que dejar gcc instalado en la imagen que se despliega.

FROM python:3.12-slim AS constructor

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build
COPY pyproject.toml ./
COPY app ./app

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN pip install --upgrade pip && pip install .


FROM python:3.12-slim AS final

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

# Usuario sin privilegios: si alguien logra ejecutar algo dentro del
# contenedor, que no lo haga como root.
RUN useradd --create-home --uid 1000 hansei

COPY --from=constructor /opt/venv /opt/venv

WORKDIR /app
COPY app ./app
COPY docker/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh && chown -R hansei:hansei /app

USER hansei

# Railway inyecta PORT y espera que el proceso escuche ahi. El valor de aqui es
# solo el de local.
ENV APP_PORT=8080
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import os,urllib.request;urllib.request.urlopen(f'http://127.0.0.1:{os.getenv(\"PORT\", os.getenv(\"APP_PORT\", \"8080\"))}/health').read()" || exit 1

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
