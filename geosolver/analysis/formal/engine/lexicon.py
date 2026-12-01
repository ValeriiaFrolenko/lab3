"""Лексична таблиця для пошуку формальних записів у тексті.

Текст ділиться на «формальні» токени (назви, числа, одиниці, оператори) і «прозу» (усе інше).
Саме за цією таблицею локатор розуміє, де запис починається й де закінчується.
"""

import re
from dataclasses import dataclass

WHITESPACE = re.compile(r"\s*")
PROSE = r"(?P<prose>\w+|[^\w\s])"


@dataclass(frozen=True)
class TokenSpec:
    """Опис одного виду токена: вид, шаблон і чи може він відкривати запис."""

    kind: str  # "name", "number", "unit", "prefix", "operator" або "contextual"
    pattern: str
    anchor: bool = False  # група формальних токенів є записом, лише якщо містить якір


@dataclass(frozen=True)
class Lexeme:
    """Знайдений у тексті токен або шматок прози."""

    spec: TokenSpec | None  # None для прози
    start: int
    end: int

    @property
    def kind(self) -> str | None:
        """Вид токена, або None для прози."""
        return None if self.spec is None else self.spec.kind


class LexicalTable:
    """Ділить текст на формальні токени й прозу. Якщо підходить кілька виразів, перемагає той,
    що стоїть раніше в переліку."""

    def __init__(self, specs, substitutions: dict):
        self._specs = {}
        alternatives = []
        for index, spec in enumerate(specs):
            pattern = spec.pattern
            for name, value in substitutions.items():
                pattern = pattern.replace("{" + name + "}", value)
            self._specs[f"t{index}"] = spec
            alternatives.append(f"(?P<t{index}>{pattern})")
        self._pattern = re.compile("|".join(alternatives + [PROSE]))

    def split(self, text: str) -> list:
        """Усі токени й проміжки прози в порядку тексту."""
        lexemes, position = [], 0
        while True:
            position = WHITESPACE.match(text, position).end()
            if position >= len(text):
                return lexemes
            match = self._pattern.match(text, position)
            lexemes.append(Lexeme(self._specs.get(match.lastgroup), position, match.end()))
            position = match.end()
