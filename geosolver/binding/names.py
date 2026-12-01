"""Ключі назв: коли дві назви позначають той самий об'єкт.

`AB` і `BA` — той самий відрізок. Кут `B` у трикутнику `ABC` і кут `ABC` — той самий кут.
Але зовнішній кут `A` — це не кут `A`, тож роль входить у ключ назви. За цими ключами
зв'язувач вирішує, які елементи треба злити в один.
"""

import re

from geosolver.model.elements import Element
from geosolver.model.statements import Problem
from geosolver.ontology.schema import ElementSchema


class NameKeys:
    """Ключі, однакові для назв одного об'єкта: `AB` і `BA`; `B` і `ABC` усередині трикутника `ABC`."""

    POINT = re.compile(r"[A-Z][0-9₀-₉]*")

    def __init__(self, schema: ElementSchema):
        self._schema = schema

    def vertices(self, problem: Problem, triangle: str) -> tuple:
        """Три літери назви трикутника, або порожньо, якщо трикутник не названий."""
        names = [item.name for item in problem.elements if item.id == triangle and item.name]
        points = self.POINT.findall(names[0]) if names else []
        return tuple(points) if len(points) == 3 else ()

    def of_element(self, problem: Problem, element: Element) -> tuple | None:
        """Ключ елемента разом з ідентифікатором трикутника, до якого він належить."""
        if element.name is None:
            return None
        family = self._schema.family(element.kind)
        key = self.key(family, element.name, self.vertices(problem, element.triangle), element.role)
        return (element.triangle,) + key

    def key(self, family: str, name: str, vertices: tuple, role: str | None = None) -> tuple:
        """Ключ назви для відрізка, кута або іншої родини елементів."""
        points = tuple(self.POINT.findall(name))
        if family == "segment":
            return (family, tuple(sorted(points)))
        if family == "angle":
            return self._angle(name, points, vertices, role)
        return (family, name)

    def _angle(self, name: str, points: tuple, vertices: tuple, role: str | None) -> tuple:
        """Кут задають вершина й дві сторони; роль бере участь у ключі, якщо вона відрізняє елемент."""
        distinguishing = role if self._schema.is_naming_role(role) else None
        if len(points) == 3:
            return ("angle", points[1], frozenset({points[0], points[2]}), distinguishing)
        if len(points) == 1 and points[0] in vertices:
            return ("angle", points[0], frozenset(set(vertices) - {points[0]}), distinguishing)
        return ("angle", name, None, distinguishing)
