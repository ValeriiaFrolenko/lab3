"""Переклад тверджень задачі в рівняння для одного читання.

Кожен факт задачі (значення, формальний запис, пропорція, уточнення) стає рівнянням над змінними
того читання, у якому елементи розставлені по стандартному трикутнику. Розв'язувач ніколи не
працює з фактами напряму — тільки з цими рівняннями.
"""

import sympy

from geosolver.errors import SolvingError
from geosolver.model.elements import Magnitude
from geosolver.model.facts import Equation as StatedEquation
from geosolver.model.facts import Negated, Product, Quantity, Quotient, Ratio, Root, Sum
from geosolver.model.statements import EquationFact, GroupRatio, Problem, Relation, ValueFact
from geosolver.ontology.ontology import Ontology
from geosolver.solving.equation import Equation
from geosolver.solving.index import ProblemIndex
from geosolver.solving.layout import Layout
from geosolver.solving.resolver import ElementResolver


class FactTranslator:
    """Записує те, що стверджує задача, як рівняння над змінними одного читання."""

    def __init__(self, problem: Problem, ontology: Ontology, layout: Layout, reference: str | None):
        self._problem = problem
        self._ontology = ontology
        self._layout = layout
        self._reference = reference
        self._resolver = ElementResolver(problem, ontology, layout)
        self._handlers = {
            Magnitude: self._magnitude, Quantity: self._quantity, Root: self._root, Negated: self._negated,
            Sum: self._sum, Product: self._product, Quotient: self._quotient,
        }

    def equations(self) -> list:
        """Усі рівняння, які дає задача в цьому читанні."""
        result = []
        for index, fact in enumerate(self._problem.facts):
            result += [Equation(item) for item in self._expressions(index, fact)]
        return result

    def orders(self) -> list:
        """Пари «менший, більший», які мусять виконуватися для обраних крайніх елементів."""
        result = []
        for index, relation in self._extrema():
            chosen = self._layout.extrema[index]
            peers = [self._length(item) for item in relation.objects]
            others = [peer for number, peer in enumerate(peers) if number != chosen]
            result += [(peers[chosen], other) if relation.kind == "min_of" else (other, peers[chosen]) for other in others]
        return result

    def query_symbol(self):
        """Змінна, значення якої просить запит."""
        magnitude = self._problem.query.magnitude
        return self._resolver.symbol(magnitude.element, magnitude.measure)

    def _extrema(self) -> list:
        return ProblemIndex(self._problem).relations(*ProblemIndex.EXTREMA)

    def _expressions(self, index: int, fact) -> list:
        """Вирази, що дорівнюють нулю, для одного факту."""
        if isinstance(fact, ValueFact):
            return [self._magnitude(fact.magnitude) - self._quantity(fact.quantity)]
        if isinstance(fact, EquationFact):
            return self._stated(fact.equation)
        if isinstance(fact, GroupRatio):
            return self._group(fact)
        if isinstance(fact, Relation) and fact.kind in ProblemIndex.EXTREMA:
            return [self._length(fact.subject) - self._length(fact.objects[self._layout.extrema[index]])]
        return []

    def _stated(self, equation: StatedEquation) -> list:
        """Формальний запис: одна рівність, або пропорція з двох відношень."""
        if isinstance(equation.lhs, Ratio) and isinstance(equation.rhs, Ratio):
            left, right = self._parts(equation.lhs), self._parts(equation.rhs)
            if len(left) != len(right):
                raise SolvingError("A proportion compares ratios with different numbers of parts")
            return [left[0] * right[i] - left[i] * right[0] for i in range(1, len(left))]
        return [self._expression(equation.lhs) - self._expression(equation.rhs)]

    def _group(self, fact: GroupRatio) -> list:
        """Пропорція між кількома елементами: усі вони кратні однаковому множнику."""
        lengths = [self._length(item) for item in fact.elements]
        return [lengths[i] * fact.parts[0] - lengths[0] * fact.parts[i] for i in range(1, len(lengths))]

    def _parts(self, ratio: Ratio) -> list:
        return [self._expression(item) for item in ratio.parts]

    def _length(self, element_id: str):
        """Змінна довжини елемента в цьому читанні."""
        kind = self._problem.element(element_id).kind
        return self._resolver.symbol(element_id, self._ontology.schema.measures(kind)[0])

    def _expression(self, node):
        """Перетворює вузол виразу на вираз sympy."""
        if type(node) not in self._handlers:
            raise SolvingError(f"Cannot use {node!r} in an equation")
        return self._handlers[type(node)](node)

    def _magnitude(self, node: Magnitude):
        return self._resolver.symbol(node.element, node.measure)

    def _quantity(self, node: Quantity):
        """Число з одиницею, переведене в базову одиницю задачі."""
        value = self._ontology.units.convert(node.value, node.unit, self._reference)
        return sympy.Rational(str(round(value, 10)))

    def _root(self, node: Root):
        return sympy.sqrt(sympy.Rational(str(node.radicand)))

    def _negated(self, node: Negated):
        return -self._expression(node.operand)

    def _sum(self, node: Sum):
        return sympy.Add(*(self._expression(item) for item in node.terms))

    def _product(self, node: Product):
        return sympy.Mul(*(self._expression(item) for item in node.factors))

    def _quotient(self, node: Quotient):
        return self._expression(node.numerator) / self._expression(node.denominator)
