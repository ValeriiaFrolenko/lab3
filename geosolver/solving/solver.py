"""Розв'язувач задачі.

Знаходить значення, яке просить запит зв'язаної задачі. Він пробує кожне читання задачі
(розташування елементів у стандартному трикутнику), виводить усе, що дають формули, і бере
значення запиту. Якщо різні читання дають різні числа, відповідь неоднозначна — і це помилка,
а не привід узяти перше-ліпше.
"""

from geosolver.errors import SolvingError
from geosolver.model.answer import Answer
from geosolver.model.statements import Problem
from geosolver.ontology.ontology import Ontology
from geosolver.solving.equation import Numbers
from geosolver.solving.propagator import LayoutRejected, Propagator
from geosolver.solving.search import LayoutSearch
from geosolver.solving.theory import Theory
from geosolver.solving.translator import FactTranslator
from geosolver.solving.units import UnitReference


class Solver:
    """Знаходить те, що просить запит зв'язаної задачі. Пробує кожне читання, виводить усе, що
    дають формули, і бере значення запиту. Відповідь, що залежить від читання, є неоднозначною,
    тож це помилка."""

    TOLERANCE = 1e-6

    def __init__(self, ontology: Ontology):
        self._ontology = ontology
        self._references = UnitReference(ontology.units)

    def solve(self, problem: Problem) -> Answer:
        """Відповідь на задачу."""
        theory = Theory(self._ontology, problem)
        reference = self._references.find(problem)
        values = [self._attempt(problem, theory, layout, reference) for layout in LayoutSearch(problem, self._ontology, theory).layouts()]
        value = self._single([item for item in values if item is not None])
        magnitude = problem.query.magnitude
        return Answer(magnitude.element, magnitude.measure, value, self._references.answer_unit(magnitude.measure, reference))

    def _attempt(self, problem: Problem, theory: Theory, layout, reference: str | None) -> float | None:
        """Значення запиту для одного читання задачі, або None, якщо це читання відпадає."""
        translator = FactTranslator(problem, self._ontology, layout, reference)
        facts = translator.equations()
        try:
            known = Propagator(theory.equations + facts + theory.implied(facts)).run({})
        except LayoutRejected:
            return None
        if not self._ordered(translator.orders(), known):
            return None
        value = known.get(translator.query_symbol())
        return None if value is None else Numbers.real(value)

    @staticmethod
    def _ordered(orders: list, known: dict) -> bool:
        """Чи не порушують знайдені значення порядок «менший/більший»."""
        for smaller, larger in orders:
            if smaller in known and larger in known and Numbers.real(known[smaller]) > Numbers.real(known[larger]) + 1e-9:
                return False
        return True

    def _single(self, values: list) -> float:
        """Єдине значення серед тих, які дали різні читання."""
        if not values:
            raise SolvingError("The problem cannot be solved: nothing determines the queried value")
        if any(abs(item - values[0]) > self.TOLERANCE * (1 + abs(values[0])) for item in values):
            raise SolvingError(f"The problem is ambiguous: its readings give different values {sorted(set(values))}")
        return values[0]
