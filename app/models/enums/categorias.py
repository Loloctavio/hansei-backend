"""categorias.py — el vocabulario cerrado que comparte con el frontend.

Espejo de `src/tipos/dominio.ts`. Si aqui se agrega una categoria, hay que
agregarla alla y en API.md: son los tres sitios que definen el contrato.
"""

from enum import StrEnum


class Categoria(StrEnum):
    SALUD = "salud"
    APRENDIZAJE = "aprendizaje"
    TRABAJO = "trabajo"
    PERSONAL = "personal"


class Frecuencia:
    """Veces por semana que toca dar el paso. 7 = todos los dias."""

    MINIMA = 1
    MAXIMA = 7
    DIARIA = 7


VERSION_DATOS = 1
