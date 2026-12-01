import sympy
from geosolver.model.statements import Construction, Problem, TriangleClass
from geosolver.ontology.ontology import Ontology
from geosolver.ontology.slots import Slots
from geosolver.solving.equation import Equation
from geosolver.solving.symbols import ExpressionParser, Symbols
class Theory:
    """Everything the ontology says about the triangles of the problem as equations: the formulas of
    the classes of every triangle, the equations of the triangles built from others, and the theorems
    that turn a stated equation into another one (equal sides lie opposite equal angles)."""
    def __init__(self, ontology: Ontology, problem: Problem):
        book = ontology.formulas
        self._by_triangle = {
            element.id: self._formulas(ontology, element.id, self._concepts(problem, element.id))
            for element in problem.elements if element.kind == "triangle"
        }
        self._constructed = [item for fact in problem.facts_of(Construction) for item in self._built(book, fact)]
        self._implications = [item for tri in self._by_triangle for item in self._theorems(book, tri)]
        self.equations = [item for items in self._by_triangle.values() for item in items] + self._constructed
    def implied(self, facts: list) -> list:
        """The equations the theorems add to the theory and the stated facts."""
        added = []
        for _ in range(3):
            keys = {key for item in self.equations + facts + added for key in item.key()}
            new = [item for condition, item in self._implications if condition in keys and not self._has(added, item)]
            if not new:
                break
            added += new
        return added
    def symmetries(self, triangle: str) -> tuple:
        """The renamings of the vertices that leave the formulas of the triangle as they are: an isosceles
        triangle looks the same when its base angles are swapped."""
        base = self._signature(triangle, Slots.identity())
        return tuple(perm for perm in Slots.permutations() if self._signature(triangle, perm) == base)
    def _signature(self, triangle: str, perm: tuple) -> frozenset:
        items = self._by_triangle[triangle]
        symbols = {symbol for item in items for symbol in item.symbols}
        mapping = {symbol: Symbols.make(triangle, Slots.rename(Symbols.local_of(symbol), perm)) for symbol in symbols}
        return frozenset(item.key(mapping) for item in items)
    @staticmethod
    def _has(items: list, item: Equation) -> bool:
        return any(other is item for other in items)
    @staticmethod
    def _concepts(problem: Problem, triangle: str) -> list:
        return ["triangle"] + [fact.concept for fact in problem.facts_of(TriangleClass) if fact.triangle == triangle]
    @staticmethod
    def _formulas(ontology: Ontology, triangle: str, concepts: list) -> list:
        parser = ExpressionParser(triangle)
        closure = ontology.classes.check_compatible(concepts)
        return [Equation(parser.equation(item.equation), Theory._allowed(triangle, item.solve_for))
                for item in ontology.formulas.for_concepts(closure)]
    @staticmethod
    def _allowed(triangle: str, names: tuple | None) -> frozenset | None:
        return None if names is None else frozenset(Symbols.make(triangle, name) for name in names)
    @staticmethod
    def _built(book, fact: Construction) -> list:
        parser = ExpressionParser(fact.triangle, fact.source)
        return [Equation(parser.equation(text)) for text in book.construction(fact.kind)]
    @staticmethod
    def _theorems(book, triangle: str) -> list:
        parser = ExpressionParser(triangle)
        return [(sympy.expand(parser.equation(item.condition)), Equation(parser.equation(item.consequence)))
                for item in book.implications]
