from dataclasses import fields, is_dataclass
from geosolver.model.facts import Quantity
from geosolver.model.statements import Problem
from geosolver.ontology.units import Units
class UnitReference:
    """The unit the problem is solved and answered in: the first unit of length that the condition uses."""
    def __init__(self, units: Units):
        self._units = units
    def find(self, problem: Problem) -> str | None:
        for fact in problem.facts:
            for quantity in self._quantities(fact):
                kind = self._units.kind(quantity.unit)
                if kind in ("length", "area"):
                    return quantity.unit if kind == "length" else quantity.unit[:-1]
        return None
    def answer_unit(self, measure: str, reference: str | None) -> str | None:
        if measure == "degrees":
            return "deg"
        return self._units.area_unit(reference) if measure == "area" else reference
    def _quantities(self, node):
        if isinstance(node, Quantity):
            yield node
        elif is_dataclass(node) and not isinstance(node, type):
            for field in fields(node):
                yield from self._quantities(getattr(node, field.name))
        elif isinstance(node, tuple):
            for item in node:
                yield from self._quantities(item)
