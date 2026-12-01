"""Ототожнення сторони, названої лише розміром.

«Висота, проведена до сторони 17 см»: у трикутника немає інших сторін, крім власних. Тож
сторона, названа тільки розміром і до якої відсилає інше твердження, — це раніше названа сторона
того самого виду з тим самим розміром. Це один об'єкт, лише якщо така сторона рівно одна; інакше
елемент лишається як є, і перевірка несуперечності скаже, що не так.
"""

from dataclasses import replace

from geosolver.binding.stage import BindingStage
from geosolver.model.elements import Element
from geosolver.model.statements import Problem, Relation, ValueFact


class SizeIdentifier(BindingStage):
    """Сторона, названа розміром, зливається з раніше названою стороною того самого розміру."""

    def apply(self, problem: Problem) -> Problem:
        mapping = {}
        for element in problem.elements:
            target = self._same_size(problem, element)
            if target is not None:
                mapping[element.id] = target
        if not mapping:
            return problem
        own = {id(fact) for fact in problem.facts_of(ValueFact) if fact.magnitude.element in mapping}
        kept = replace(problem, facts=tuple(fact for fact in problem.facts if id(fact) not in own))
        return kept.remapped(mapping)

    def _same_size(self, problem: Problem, element: Element) -> str | None:
        """Єдина раніше згадана сторона з тим самим розміром, або None."""
        if element.name or element.role or element.selector or not self._is_referred_to(problem, element):
            return None
        own = [fact for fact in problem.facts_of(ValueFact) if fact.magnitude.element == element.id]
        if len(own) != 1:
            return None
        earlier = {item.id for item in problem.elements[:problem.position(element.id)]
                   if item.kind == element.kind and item.triangle == element.triangle}
        same = {fact.magnitude.element for fact in problem.facts_of(ValueFact)
                if fact.magnitude.element in earlier and fact.magnitude.measure == own[0].magnitude.measure
                and fact.quantity == own[0].quantity}
        return same.pop() if len(same) == 1 else None

    @staticmethod
    def _is_referred_to(problem: Problem, element: Element) -> bool:
        """Чи згадує цей елемент якесь відношення."""
        return any(element.id == fact.subject or element.id in fact.objects for fact in problem.facts_of(Relation))
