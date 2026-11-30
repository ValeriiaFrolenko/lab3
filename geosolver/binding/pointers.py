from dataclasses import replace
from geosolver.binding.stage import BindingStage
from geosolver.errors import BindingError
from geosolver.model.elements import Pointer
from geosolver.model.statements import Problem, Relation
class PointerResolver(BindingStage):
    """"This side", "them": a pointer stands for the last elements of its kind mentioned before the element
    it is written for. If there are fewer of them than the pointer needs, the text is not understood."""
    def apply(self, problem: Problem) -> Problem:
        facts = tuple(
            self._relation(problem, fact) if isinstance(fact, Relation) else fact for fact in problem.facts
        )
        return replace(problem, facts=facts)
    def _relation(self, problem: Problem, relation: Relation) -> Relation:
        position = problem.position(relation.subject)
        objects = []
        for item in relation.objects:
            objects += self._targets(problem, item, position, relation) if isinstance(item, Pointer) else [item]
        return replace(relation, objects=tuple(objects))
    @staticmethod
    def _targets(problem: Problem, pointer: Pointer, position: int, relation: Relation) -> list:
        candidates = [item.id for item in problem.elements[:position] if item.kind == pointer.kind]
        if len(candidates) < pointer.count:
            raise BindingError(
                f"{relation.kind} of {relation.subject!r} points at {pointer.count} x {pointer.kind}, "
                f"but only {len(candidates)} were mentioned before it"
            )
        return candidates[len(candidates) - pointer.count:]
