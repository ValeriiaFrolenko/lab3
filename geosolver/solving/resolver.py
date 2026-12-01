"""Якою змінною описується вимір елемента.

Довжина медіани, проведеної до сторони `c`, — це `T.m_c`. До якої саме сторони проведено відрізок,
каже читання задачі та відношення самого елемента: `drawn_to` для висоти, `divides` для відрізка,
що ділить сторону, `bisects` для бісектриси кута.
"""

from geosolver.errors import SolvingError
from geosolver.model.elements import Element
from geosolver.ontology.ontology import Ontology
from geosolver.ontology.slots import Slots
from geosolver.solving.index import ProblemIndex
from geosolver.solving.layout import Layout
from geosolver.solving.names import NameResolver
from geosolver.solving.symbols import Symbols


class ElementResolver:
    """Змінна, яка зберігає вимір елемента: довжина медіани до сторони `c` — це `T.m_c`."""

    CEVIANS = ("altitude", "median", "bisector")
    SEGMENTS = ("midline", "segment")

    def __init__(self, problem, ontology: Ontology, layout: Layout):
        self._problem = problem
        self._variables = ontology.variables
        self._layout = layout
        self._index = ProblemIndex(problem)

    def symbol(self, element_id: str, measure: str):
        """Змінна виміру елемента в цьому читанні."""
        element = self._problem.element(element_id)
        if element.kind == "part" and self._layout.slot(element.id) is None:
            return Symbols.make(element.triangle, f"~{element.id}.{measure}")  # частина, що лише називає іншу
        template = self._template(element, measure)
        return Symbols.make(element.triangle, template.format(slot=self._slot(element)))

    def _template(self, element: Element, measure: str) -> str:
        """Шаблон імені змінної; половина й зовнішній кут мають власні варіанти."""
        if element.kind == "angle" and NameResolver.is_half(element, self._layout.vertices(element.triangle)):
            return self._variables.variant("half")
        if element.kind == "angle" and element.role == "exterior":
            return self._variables.variant("exterior")
        return self._variables.template(element.kind, measure)

    def _slot(self, element: Element) -> str | None:
        """До якої сторони чи вершини належить елемент."""
        if element.kind in self.CEVIANS:
            return self._cevian_side(element)
        if element.kind in self.SEGMENTS:
            return self._midline_side(element)
        return self._layout.slot(element.id)

    def _cevian_side(self, element: Element) -> str:
        """Сторона, до якої проведено відрізок: із відношень, із кута, або з самого читання."""
        for kind in ("drawn_to", "divides"):
            side = self._index.target(kind, element.id)
            if side is not None:
                return self._side_token(side)
        angle = self._index.target("bisects", element.id)
        if angle is None and self._layout.slot(element.id) is not None:
            return self._layout.slot(element.id)
        if angle is None:
            raise SolvingError(f"Cannot tell to which side {element.kind} {element.id!r} is drawn")
        return self._side_token(angle).lower()

    def _midline_side(self, element: Element) -> str:
        """Середня лінія паралельна тій стороні, яку називає текст; інакше відрізок між серединами двох
        сторін паралельний третій."""
        parallel = self._index.target("parallel_to", element.id)
        if parallel is not None:
            return self._side_token(parallel)
        sides = []
        for letter in element.name or "":
            point = self._index.named("point", letter)
            parent = self._index.target("midpoint_of", point.id) if point else None
            if parent is not None:
                sides.append(self._side_token(parent))
        if len(sides) != 2 or sides[0] == sides[1]:
            raise SolvingError(f"Cannot tell what the segment {element.name!r} is")
        return next(char for char in Slots.SIDES if char not in sides)

    def _side_token(self, element_id: str) -> str:
        """Слот, який цей елемент займає в читанні."""
        token = self._layout.slot(element_id)
        if token is None:
            raise SolvingError(f"The element {element_id!r} has no place in the triangle")
        return token
