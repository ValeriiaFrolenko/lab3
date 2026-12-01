from geosolver.errors import SolvingError
from geosolver.model.elements import Element
from geosolver.ontology.slots import Slots
class NameResolver:
    """Turns the name of a side or an angle into a position in the standard triangle, using the vertices
    the letters of the triangle's name stand for."""
    def token(self, element: Element, vertices: dict) -> str:
        if element.kind == "side":
            return self._side(element.name, vertices)
        return self._angle(element.name, vertices)
    @staticmethod
    def is_half(element: Element, vertices: dict) -> bool:
        """ABD where D is not a vertex: the angle between a side and the bisector, half of the angle B."""
        name = element.name or ""
        return element.kind == "angle" and len(name) == 3 and (name[0] not in vertices or name[2] not in vertices)
    @staticmethod
    def _side(name: str, vertices: dict) -> str:
        ends = {vertices[letter] for letter in name if letter in vertices}
        if len(name) != 2 or len(ends) != 2:
            raise SolvingError(f"The side {name!r} does not join two vertices of the triangle")
        return next(vertex for vertex in Slots.VERTICES if vertex not in ends).lower()
    @staticmethod
    def _angle(name: str, vertices: dict) -> str:
        vertex = name if len(name) == 1 else name[1:2]
        if len(name) not in (1, 3) or vertex not in vertices:
            raise SolvingError(f"The angle {name!r} is not at a vertex of the triangle")
        return vertices[vertex]
