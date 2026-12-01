import sympy
from geosolver.ontology.slots import Slots
class Symbols:
    """The variables of the equations. Every variable belongs to one triangle: T.a is the side a of the
    triangle T, T2.p is the perimeter of the triangle T2. All of them are positive numbers."""
    @staticmethod
    def make(triangle: str, local: str) -> sympy.Symbol:
        return sympy.Symbol(f"{triangle}.{local}", positive=True)
    @staticmethod
    def triangle_of(symbol: sympy.Symbol) -> str:
        return symbol.name.partition(".")[0]
    @staticmethod
    def local_of(symbol: sympy.Symbol) -> str:
        return symbol.name.partition(".")[2]
class ExpressionParser:
    """Reads an equation of the formula book for one triangle. A name with the prefix `source_` belongs
    to the triangle the given one is built from."""
    SOURCE_PREFIX = "source_"
    def __init__(self, triangle: str, source: str | None = None):
        self._triangle = triangle
        self._source = source
    def equation(self, text: str) -> sympy.Expr:
        """The left side minus the right side."""
        left, right = text.split("=")
        table = self._table(text)
        return sympy.sympify(left, locals=table) - sympy.sympify(right, locals=table)
    def _table(self, text: str) -> dict:
        names = set(Slots.IDENTIFIER.findall(text)) - Slots.FUNCTIONS
        return {name: self._symbol(name) for name in names}
    def _symbol(self, name: str) -> sympy.Symbol:
        if name.startswith(self.SOURCE_PREFIX):
            return Symbols.make(self._source, name[len(self.SOURCE_PREFIX):])
        return Symbols.make(self._triangle, name)
