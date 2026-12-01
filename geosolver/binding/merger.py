"""Злиття елементів, які позначають один об'єкт.

Два елементи — один об'єкт, якщо в них однакова назва (`AB` і `BA`), однакова унікальна роль
(у трикутника одна основа, одна гіпотенуза) або однакове уточнення «той, що лишився»
(«третя сторона»). Перша згадка лишається, пізніші перенаправляються на неї.
"""

from dataclasses import replace

from geosolver.binding.names import NameKeys
from geosolver.binding.stage import BindingStage
from geosolver.errors import BindingError
from geosolver.model.elements import Element
from geosolver.model.statements import Problem
from geosolver.ontology.schema import ElementSchema


class ElementMerger(BindingStage):
    """Елементи, що є одним об'єктом, стають одним: перша згадка лишається, решта на неї вказують."""

    def __init__(self, schema: ElementSchema, keys: NameKeys):
        self._schema = schema
        self._names = keys

    def apply(self, problem: Problem) -> Problem:
        survivors, mapping, combined = {}, {}, {}
        for element in problem.elements:
            keys = self._keys(problem, element)
            targets = {survivors[key] for key in keys if key in survivors}
            if len(targets) > 1:
                raise BindingError(f"{element.id!r} would join several different elements: {sorted(targets)}")
            target = targets.pop() if targets else element.id
            survivors.update(dict.fromkeys(keys, target))
            if target != element.id:
                mapping[element.id] = target
                combined[target] = self._combine(problem, combined.get(target) or problem.element(target), element)
        result = problem.remapped(mapping)
        return replace(result, elements=tuple(combined.get(item.id, item) for item in result.elements))

    def _keys(self, problem: Problem, element: Element) -> list:
        """Ключі, за якими елемент може збігтися з іншим."""
        keys = [self._names.of_element(problem, element)]
        if self._schema.is_unique_role(element.kind, element.role):
            keys.append(("role", element.kind, element.role, element.triangle))
        if element.selector and self._schema.selector_mode(element.selector) == "remaining":
            keys.append(("remaining", element.kind, element.triangle))
        return [key for key in keys if key is not None]

    def _combine(self, problem: Problem, kept: Element, other: Element) -> Element:
        """Зливає два описи одного об'єкта, перевіряючи, що вони не суперечать."""
        names = (self._names.of_element(problem, kept), self._names.of_element(problem, other))
        if None not in names and names[0] != names[1]:
            raise BindingError(f"{kept.name!r} and {other.name!r} cannot be one element")
        return replace(
            kept, kind=self._kind(kept, other), name=kept.name or other.name,
            role=self._same(kept.role, other.role), selector=self._same(kept.selector, other.selector),
        )

    def _kind(self, kept: Element, other: Element) -> str:
        """Вид злитого елемента; загальний вид поступається конкретному."""
        generic = self._schema.generic_kind
        if kept.kind == other.kind or other.kind == generic:
            return kept.kind
        if kept.kind == generic:
            return other.kind
        raise BindingError(f"{kept.id!r} is a {kept.kind} and {other.id!r} is a {other.kind}: not one element")

    @staticmethod
    def _same(first: str | None, second: str | None) -> str | None:
        """Спільне значення двох ознак; суперечність — помилка."""
        if first is not None and second is not None and first != second:
            raise BindingError(f"{first!r} contradicts {second!r}")
        return first if first is not None else second
