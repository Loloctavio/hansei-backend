"""Hash de contrasenas, tokens y normalizacion de correos."""

import pytest

from app.core.exceptions import DatosInvalidos, NoAutorizado
from app.core.security import (
    crear_token,
    hashear_password,
    leer_token,
    normalizar_email,
    validar_password,
    verificar_password,
)


def test_el_hash_no_es_la_contrasena():
    hash_ = hashear_password("una-contrasena-larga")
    assert "una-contrasena-larga" not in hash_
    assert verificar_password("una-contrasena-larga", hash_)
    assert not verificar_password("otra-cosa", hash_)


def test_dos_hashes_de_la_misma_contrasena_son_distintos():
    """La sal hace que dos usuarios con la misma contrasena tengan hashes
    distintos. Sin esto, la base delata que dos cuentas la comparten."""
    assert hashear_password("misma") != hashear_password("misma")


def test_verificar_sin_hash_guardado_es_falso_pero_no_revienta():
    """El camino del correo inexistente: se verifica contra el senuelo para
    que el tiempo de respuesta no delate que la cuenta no existe."""
    assert verificar_password("lo-que-sea", None) is False


def test_la_politica_de_contrasena_rechaza_las_cortas():
    with pytest.raises(DatosInvalidos) as e:
        validar_password("corta")
    assert "password" in (e.value.campos or {})


def test_el_token_se_lee_de_vuelta():
    emitido = crear_token("507f1f77bcf86cd799439011")
    contenido = leer_token(emitido.token)
    assert contenido["sub"] == "507f1f77bcf86cd799439011"
    assert contenido["jti"] == emitido.jti


def test_un_token_manipulado_no_pasa():
    emitido = crear_token("507f1f77bcf86cd799439011")
    roto = emitido.token[:-3] + "aaa"
    with pytest.raises(NoAutorizado):
        leer_token(roto)


def test_los_correos_se_normalizan():
    """Sin esto, Octavio@X.com y octavio@x.com serian dos cuentas distintas y
    el indice unico no lo impediria."""
    assert normalizar_email("  Octavio@Ejemplo.COM ") == "octavio@ejemplo.com"
