"""Las claves de fecha, que es donde mas facil se rompe el contrato."""

from datetime import UTC, datetime, timedelta

import pytest

from app.core.exceptions import DatosInvalidos
from app.utils.datetime_utils import es_clave_fecha, es_futura
from app.utils.validators import clave_fecha


def test_acepta_el_formato_del_frontend():
    assert es_clave_fecha("2026-08-17")


@pytest.mark.parametrize(
    "valor",
    ["17-08-2026", "2026-8-17", "2026-08-17T00:00:00Z", "", "hoy", None, 20260817],
)
def test_rechaza_cualquier_otra_cosa(valor):
    assert not es_clave_fecha(valor)


def test_rechaza_dias_que_no_existen():
    """El patron por si solo dejaria pasar un 31 de febrero."""
    assert not es_clave_fecha("2026-02-31")


def test_un_dia_muy_futuro_se_rechaza():
    lejano = (datetime.now(UTC) + timedelta(days=30)).date().isoformat()
    assert es_futura(lejano)
    with pytest.raises(DatosInvalidos):
        clave_fecha(lejano)


def test_manana_todavia_se_acepta_por_los_husos():
    """Ninguna peticion trae el huso del usuario. El margen de UTC+14 evita
    rechazar el dia legitimo de quien vive al otro lado de la linea de fecha."""
    manana = (datetime.now(UTC) + timedelta(days=1)).date().isoformat()
    assert clave_fecha(manana) == manana


def test_desde_permite_futuro_porque_es_un_limite_inferior():
    lejano = (datetime.now(UTC) + timedelta(days=30)).date().isoformat()
    assert clave_fecha(lejano, permitir_futuro=True) == lejano
