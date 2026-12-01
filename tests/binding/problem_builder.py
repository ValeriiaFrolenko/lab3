"""Побудова задачі зі скороченого опису.

`ProblemBuilder` перетворює компактний запис із `problem_cases.json` на `Problem`. Це саме те, що
видобування з тексту має дати пізніше; тут задача написана вручну, щоб перевірити розв'язувач і
зв'язувач окремо від розбору мови.
"""

from geosolver.model.elements import Element, Magnitude, Pointer
from geosolver.model.facts import Equation, Quantity, Reference, Sum
from geosolver.model.statements import (
    Construction, EquationFact, GroupRatio, Problem, Query, Relation, TriangleClass, ValueFact,
)
class ProblemBuilder:
    """Будує `Problem` зі скороченого опису, який використовує `problem_cases.json`."""

    REFERENCES = {"seg": "segment", "ang": "angle"}
    @classmethod
    def build(cls, spec: dict) -> Problem:
        elements = tuple(Element(**item) for item in spec.get("elements", []))
        facts = tuple(cls._fact(item) for item in spec.get("facts", []))
        return Problem(elements, facts, Query(cls._magnitude(spec["query"])))
    @classmethod
    def _fact(cls, item: dict):
        kind = item["type"]
        if kind == "class":
            return TriangleClass(item["concept"], item.get("triangle", "T"))
        if kind == "value":
            return ValueFact(cls._magnitude(item), Quantity(item["value"], item["unit"]))
        if kind == "equation":
            return EquationFact(Equation(cls._expression(item["lhs"]), cls._expression(item["rhs"])))
        if kind == "ratio":
            return GroupRatio(tuple(item["elements"]), tuple(item["parts"]))
        if kind == "relation":
            return Relation(item["kind"], item["subject"], tuple(cls._object(o) for o in item["objects"]))
        return Construction(item["triangle"], item["source"], item["kind"])
    @staticmethod
    def _magnitude(item: dict) -> Magnitude:
        return Magnitude(item["target"], item["measure"])
    @staticmethod
    def _object(item):
        return Pointer(item["pointer"], item.get("count", 1)) if isinstance(item, dict) else item
    @classmethod
    def _expression(cls, item):
        if isinstance(item, str):
            prefix, _, name = item.partition(":")
            return Reference(cls.REFERENCES[prefix], name)
        if "sum" in item:
            return Sum(tuple(cls._expression(term) for term in item["sum"]))
        return Quantity(item["q"], item["u"])
