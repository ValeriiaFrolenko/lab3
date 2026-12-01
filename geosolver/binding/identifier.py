from dataclasses import replace

from geosolver.binding.stage import BindingStage
from geosolver.model.elements import Element
from geosolver.model.statements import Problem, Relation, ValueFact


class SizeIdentifier(BindingStage):
    """\"The altitude drawn to the side 17 cm\": a triangle has no sides but its own, so a side that the text
    identifies only by its size, and that another statement refers to, is the earlier side of the same
    kind with this size. It is one object only if there is exactly one such side; otherwise it stays as it
    is and the consistency check reports what is wrong."""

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
        return any(element.id == fact.subject or element.id in fact.objects for fact in problem.facts_of(Relation))
