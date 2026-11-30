from dataclasses import dataclass
MAIN_TRIANGLE = "T"  # the id of the triangle the problem is about
@dataclass(frozen=True)
class Element:
    """One object of the problem as the text describes it: a kind, a name if it has one, a role and a
    selector. What kinds, roles and selectors mean is defined by the ontology, not here.
    A triangle element belongs to itself, so its id is also its `triangle`."""
    id: str
    kind: str  # triangle, side, angle, altitude, median, bisector, point, incircle...
    name: str | None = None  # AB, B, BAC; absent for "the legs", "the third side"
    role: str | None = None  # leg, hypotenuse, base, lateral, exterior...
    selector: str | None = None  # smaller, smallest, third, unknown...
    triangle: str = MAIN_TRIANGLE
@dataclass(frozen=True)
class Pointer:
    """"This side", "them": the last `count` elements of the kind that were mentioned before.
    The binder replaces it with element ids."""
    kind: str
    count: int = 1
@dataclass(frozen=True)
class Magnitude:
    """What can be measured: the length of a side, the measure of an angle, the area of a triangle."""
    element: str
    measure: str  # length, degrees, perimeter, area, radius, diameter
    def remap(self, mapping: dict) -> "Magnitude":
        return Magnitude(mapping.get(self.element, self.element), self.measure)
