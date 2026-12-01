"""Розкриття займенників.

«Ця сторона», «неї», «вони» вказують на останні елементи свого виду, згадані раніше за той
елемент, до якого належить висловлювання. Якщо таких елементів менше, ніж потребує вказівник,
текст не зрозумілий — це помилка, а не здогад.
"""

from dataclasses import replace

from geosolver.binding.stage import BindingStage
from geosolver.errors import BindingError
from geosolver.model.elements import Pointer
from geosolver.model.statements import Problem, Relation


class PointerResolver(BindingStage):
    """«Ця сторона», «вони»: вказівник стає останніми елементами свого виду, згаданими раніше."""

    def apply(self, problem: Problem) -> Problem:
        facts = tuple(
            self._relation(problem, fact) if isinstance(fact, Relation) else fact for fact in problem.facts
        )
        return replace(problem, facts=facts)

    def _relation(self, problem: Problem, relation: Relation) -> Relation:
        """Замінює вказівники в одному відношенні на конкретні елементи."""
        position = problem.position(relation.subject)
        objects = []
        for item in relation.objects:
            objects += self._targets(problem, item, position, relation) if isinstance(item, Pointer) else [item]
        return replace(relation, objects=tuple(objects))

    @staticmethod
    def _targets(problem: Problem, pointer: Pointer, position: int, relation: Relation) -> list:
        """Останні елементи потрібного виду, згадані до позиції."""
        candidates = [item.id for item in problem.elements[:position] if item.kind == pointer.kind]
        if len(candidates) < pointer.count:
            raise BindingError(
                f"{relation.kind} of {relation.subject!r} points at {pointer.count} x {pointer.kind}, "
                f"but only {len(candidates)} were mentioned before it"
            )
        return candidates[len(candidates) - pointer.count:]
