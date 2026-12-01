"""Змінні рівнянь і читання формул з даних.

Кожна змінна належить одному трикутнику: `T.a` — сторона `a` трикутника `T`, `T2.p` — периметр
трикутника `T2`. Усі вони додатні. `ExpressionParser` читає рівняння формули для конкретного
трикутника; ім'я з префіксом `source_` належить трикутнику, з якого цей побудовано.
"""

import sympy

from geosolver.ontology.slots import Slots


class Symbols:
    """Змінні рівнянь. Кожна належить одному трикутнику й задана додатною."""

    @staticmethod
    def make(triangle: str, local: str) -> sympy.Symbol:
        return sympy.Symbol(f"{triangle}.{local}", positive=True)

    @staticmethod
    def triangle_of(symbol: sympy.Symbol) -> str:
        """Трикутник, до якого належить змінна."""
        return symbol.name.partition(".")[0]

    @staticmethod
    def local_of(symbol: sympy.Symbol) -> str:
        """Локальна частина імені без трикутника."""
        return symbol.name.partition(".")[2]


class ExpressionParser:
    """Читає рівняння зі збірки формул для одного трикутника."""

    SOURCE_PREFIX = "source_"

    def __init__(self, triangle: str, source: str | None = None):
        self._triangle = triangle
        self._source = source

    def equation(self, text: str) -> sympy.Expr:
        """Ліва частина мінус права."""
        left, right = text.split("=")
        table = self._table(text)
        return sympy.sympify(left, locals=table) - sympy.sympify(right, locals=table)

    def _table(self, text: str) -> dict:
        """Усі імена змінних у тексті формули, крім назв функцій."""
        names = set(Slots.IDENTIFIER.findall(text)) - Slots.FUNCTIONS
        return {name: self._symbol(name) for name in names}

    def _symbol(self, name: str) -> sympy.Symbol:
        """Змінна для імені; префікс source_ переносить її у вихідний трикутник."""
        if name.startswith(self.SOURCE_PREFIX):
            return Symbols.make(self._source, name[len(self.SOURCE_PREFIX):])
        return Symbols.make(self._triangle, name)
