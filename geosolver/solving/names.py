"""Перетворення назви в позицію стандартного трикутника.

Назва сторони (`AB`) або кута (`BAC`) визначає місце в стандартному трикутнику через те, якою
вершиною вважається кожна літера назви трикутника. Кут із трьох літер, дві з яких не є вершинами,
— це половина кута, утворена бісектрисою.
"""

from geosolver.errors import SolvingError
from geosolver.model.elements import Element
from geosolver.ontology.slots import Slots


class NameResolver:
    """Перетворює назву сторони або кута в позицію в стандартному трикутнику."""

    def token(self, element: Element, vertices: dict) -> str:
        """Слот, який займає елемент із цією назвою."""
        if element.kind == "side":
            return self._side(element.name, vertices)
        return self._angle(element.name, vertices)

    @staticmethod
    def is_half(element: Element, vertices: dict) -> bool:
        """ABD, де D не є вершиною: кут між стороною й бісектрисою, половина кута B."""
        name = element.name or ""
        return element.kind == "angle" and len(name) == 3 and (name[0] not in vertices or name[2] not in vertices)

    @staticmethod
    def _side(name: str, vertices: dict) -> str:
        """Сторона сполучає дві вершини; її слот — третя вершина."""
        ends = {vertices[letter] for letter in name if letter in vertices}
        if len(name) != 2 or len(ends) != 2:
            raise SolvingError(f"The side {name!r} does not join two vertices of the triangle")
        return next(vertex for vertex in Slots.VERTICES if vertex not in ends).lower()

    @staticmethod
    def _angle(name: str, vertices: dict) -> str:
        """Кут задає вершину: одну літеру або середню з трьох."""
        vertex = name if len(name) == 1 else name[1:2]
        if len(name) not in (1, 3) or vertex not in vertices:
            raise SolvingError(f"The angle {name!r} is not at a vertex of the triangle")
        return vertices[vertex]
