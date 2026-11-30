from dataclasses import dataclass, replace
from geosolver.errors import BindingError
from geosolver.model.elements import MAIN_TRIANGLE, Element, Magnitude
from geosolver.model.facts import Equation, Quantity
# Every statement can rewrite the element ids it mentions: remap({"e4": "e1"}) says "e4 is e1".
@dataclass(frozen=True)
class TriangleClass:
    """The triangle is isosceles, right... The concept names come from the ontology."""
    concept: str
    triangle: str = MAIN_TRIANGLE
    def remap(self, mapping: dict) -> "TriangleClass":
        return replace(self, triangle=mapping.get(self.triangle, self.triangle))
@dataclass(frozen=True)
class ValueFact:
    """The magnitude is known: "the leg is 6 cm"."""
    magnitude: Magnitude
    quantity: Quantity
    def remap(self, mapping: dict) -> "ValueFact":
        return replace(self, magnitude=self.magnitude.remap(mapping))
@dataclass(frozen=True)
class EquationFact:
    """A formal record such as AB = BC. Before binding it refers to names (Reference), after binding to
    magnitudes of elements (Magnitude)."""
    equation: Equation
    def remap(self, mapping: dict) -> "EquationFact":
        return self
@dataclass(frozen=True)
class GroupRatio:
    """The elements relate as the parts: sides 2 : 3 : 4."""
    elements: tuple
    parts: tuple
    def remap(self, mapping: dict) -> "GroupRatio":
        return replace(self, elements=tuple(mapping.get(item, item) for item in self.elements))
@dataclass(frozen=True)
class Relation:
    """A link between elements: the median is drawn to a side, the angle lies between two sides.
    An object may be a Pointer until the problem is bound."""
    kind: str
    subject: str
    objects: tuple
    def remap(self, mapping: dict) -> "Relation":
        objects = tuple(mapping.get(item, item) if isinstance(item, str) else item for item in self.objects)
        return replace(self, subject=mapping.get(self.subject, self.subject), objects=objects)
@dataclass(frozen=True)
class Construction:
    """A triangle built from another one: the triangle whose sides are the midlines of the given triangle."""
    triangle: str
    source: str
    kind: str
    def remap(self, mapping: dict) -> "Construction":
        return replace(self, triangle=mapping.get(self.triangle, self.triangle),
                       source=mapping.get(self.source, self.source))
@dataclass(frozen=True)
class Query:
    """What to find."""
    magnitude: Magnitude
    def remap(self, mapping: dict) -> "Query":
        return Query(self.magnitude.remap(mapping))
@dataclass(frozen=True)
class Problem:
    """A problem the solver can work with: elements, statements about them and the query.
    The order of the elements is the order of mention in the text."""
    elements: tuple
    facts: tuple
    query: Query
    def __post_init__(self):
        ids = [element.id for element in self.elements]
        if len(set(ids)) != len(ids):
            raise BindingError(f"Element ids are not unique: {sorted(item for item in ids if ids.count(item) > 1)}")
    def element(self, element_id: str) -> Element:
        for element in self.elements:
            if element.id == element_id:
                return element
        raise BindingError(f"Unknown element {element_id!r}")
    def position(self, element_id: str) -> int:
        return self.elements.index(self.element(element_id))
    def facts_of(self, fact_type: type) -> tuple:
        return tuple(fact for fact in self.facts if isinstance(fact, fact_type))
    def remapped(self, mapping: dict) -> "Problem":
        """Removes the elements named in the mapping and redirects every statement to their replacements."""
        elements = tuple(item for item in self.elements if item.id not in mapping)
        facts = tuple(fact.remap(mapping) for fact in self.facts)
        return replace(self, elements=elements, facts=facts, query=self.query.remap(mapping))
    def with_added(self, elements: tuple = (), facts: tuple = ()) -> "Problem":
        new_facts = tuple(fact for fact in facts if fact not in self.facts)
        return replace(self, elements=self.elements + tuple(elements), facts=self.facts + new_facts)
