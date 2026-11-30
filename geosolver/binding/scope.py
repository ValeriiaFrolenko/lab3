from geosolver.binding.names import NameKeys
from geosolver.model.elements import MAIN_TRIANGLE, Element, Magnitude
from geosolver.model.facts import Reference
from geosolver.model.statements import Problem
from geosolver.ontology.schema import ElementSchema
class ElementScope:
    """Finds the element that a name in a formal record denotes. A name the text did not describe
    (the side AB that is only written in "AB = 6") gets an element of its own."""
    def __init__(self, problem: Problem, schema: ElementSchema, keys: NameKeys):
        self.elements = list(problem.elements)
        self._problem = problem
        self._schema = schema
        self._keys = keys
        self._vertices = keys.vertices(problem, MAIN_TRIANGLE)
    def magnitude(self, reference: Reference) -> Magnitude:
        measure = self._schema.reference_measure(reference.kind)
        if self._schema.is_figure_measure(measure):
            return Magnitude(MAIN_TRIANGLE, measure)
        return Magnitude(self._element(reference).id, measure)
    def _element(self, reference: Reference) -> Element:
        key = (MAIN_TRIANGLE,) + self._keys.key(reference.kind, reference.name, self._vertices)
        for element in self.elements:
            if self._keys.of_element(self._problem, element) == key:
                return element
        element = Element(f"{self._kind(reference)}:{reference.name}", self._kind(reference), name=reference.name)
        self.elements.append(element)
        return element
    def _kind(self, reference: Reference) -> str:
        if reference.kind == "angle":
            return "angle"
        points = NameKeys.POINT.findall(reference.name)
        return "side" if len(points) == 2 and set(points) <= set(self._vertices) else self._schema.generic_kind
