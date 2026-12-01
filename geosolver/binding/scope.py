"""Пошук елемента за назвою у формальному записі.

`ElementScope` знаходить елемент, який позначає назва із запису. Якщо текст цю назву ніде не
описав (сторона `AB`, що є лише в записі «AB = 6»), для неї створюється власний елемент — інакше
рівняння втратило б сенс.
"""

from geosolver.binding.names import NameKeys
from geosolver.model.elements import MAIN_TRIANGLE, Element, Magnitude
from geosolver.model.facts import Reference
from geosolver.model.statements import Problem
from geosolver.ontology.schema import ElementSchema


class ElementScope:
    """Знаходить елемент, який позначає назва у формальному записі."""

    def __init__(self, problem: Problem, schema: ElementSchema, keys: NameKeys):
        self.elements = list(problem.elements)
        self._problem = problem
        self._schema = schema
        self._keys = keys
        self._vertices = keys.vertices(problem, MAIN_TRIANGLE)

    def magnitude(self, reference: Reference) -> Magnitude:
        """Вимірювана величина для назви; периметр і площа належать трикутнику загалом."""
        measure = self._schema.reference_measure(reference.kind)
        if self._schema.is_figure_measure(measure):
            return Magnitude(MAIN_TRIANGLE, measure)
        return Magnitude(self._element(reference).id, measure)

    def _element(self, reference: Reference) -> Element:
        """Наявний елемент із цією назвою, або новий."""
        key = (MAIN_TRIANGLE,) + self._keys.key(reference.kind, reference.name, self._vertices)
        for element in self.elements:
            if self._keys.of_element(self._problem, element) == key:
                return element
        element = Element(f"{self._kind(reference)}:{reference.name}", self._kind(reference), name=reference.name)
        self.elements.append(element)
        return element

    def _kind(self, reference: Reference) -> str:
        """Вид елемента за назвою: кут, сторона або загальний відрізок."""
        if reference.kind == "angle":
            return "angle"
        points = NameKeys.POINT.findall(reference.name)
        return "side" if len(points) == 2 and set(points) <= set(self._vertices) else self._schema.generic_kind
