"""Семантика формальних записів.

Розібраний запис ще не означає нічого: `A = 5` може бути кутом або відрізком, а `ABCD` — не назва
нічого. `SemanticAnalyzer` перетворює плейсхолдери на справжні назви й перевіряє, що кожна назва
може позначати те, що каже запис, а одиниця відповідає величині.
"""

import re
from dataclasses import fields, is_dataclass, replace

from geosolver.analysis.formal.actions import RawReference
from geosolver.analysis.formal.vocabulary import Vocabulary
from geosolver.errors import FormalSemanticError
from geosolver.model.entities import EntityTable
from geosolver.model.facts import Equation, Quantity, Reference

POINT = re.compile(r"[A-Z]")


class SemanticAnalyzer:
    """Розкриває плейсхолдери в назви й перевіряє, що кожна назва може позначати те, що каже запис."""

    def __init__(self, vocabulary: Vocabulary):
        self._symbols = vocabulary.symbols
        self._reference_units = vocabulary.reference_units
        self._allowed_points = {
            "angle": vocabulary.angle_name_lengths,
            "segment": vocabulary.segment_name_lengths,
        }

    def resolve(self, value, entities: EntityTable):
        """Проходить деревом запису й замінює сирі посилання на справжні назви."""
        if isinstance(value, RawReference):
            return self._reference(value, entities)
        if isinstance(value, tuple):
            return tuple(self.resolve(item, entities) for item in value)
        if isinstance(value, Equation):
            return self._checked(Equation(self.resolve(value.lhs, entities), self.resolve(value.rhs, entities)))
        if is_dataclass(value):
            changes = {item.name: self.resolve(getattr(value, item.name), entities) for item in fields(value)}
            return replace(value, **changes)
        return value

    def _checked(self, equation: Equation) -> Equation:
        """Назва, прирівняна до числа з одиницею, мусить мати розмірність цієї одиниці."""
        for name, number in ((equation.lhs, equation.rhs), (equation.rhs, equation.lhs)):
            if isinstance(name, Reference) and isinstance(number, Quantity) and number.unit is not None:
                if number.unit not in self._reference_units[name.kind]:
                    raise FormalSemanticError(f"{name.name!r} ({name.kind}) cannot be measured in {number.unit!r}")
        return equation

    def _reference(self, raw: RawReference, entities: EntityTable) -> Reference:
        """Справжня назва за плейсхолдером, з перевіркою, що вона може позначати потрібний вид."""
        name = entities.name_of(raw.placeholder)
        if name is None:
            raise FormalSemanticError(f"Unknown entity {raw.placeholder!r} (position {raw.position})")
        if raw.kind == "segment" and name in self._symbols:
            return Reference(self._symbols[name], name)
        if len(POINT.findall(name)) not in self._allowed_points[raw.kind]:
            raise FormalSemanticError(f"{name!r} cannot name: {raw.kind} (position {raw.position})")
        return Reference(raw.kind, name)
