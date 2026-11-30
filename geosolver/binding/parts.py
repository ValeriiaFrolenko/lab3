from geosolver.binding.stage import BindingStage
from geosolver.errors import BindingError
from geosolver.model.elements import Element
from geosolver.model.statements import Problem, Relation
class PartsBuilder(BindingStage):
    """A cevian that divides a side cuts it into two parts. They are created here, so that "the smaller of
    the segments" has something to choose from."""
    def apply(self, problem: Problem) -> Problem:
        elements, facts = [], []
        for relation in problem.facts_of(Relation):
            if relation.kind == "divides":
                self._parts(problem, relation, elements, facts)
        return problem.with_added(tuple(elements), tuple(facts))
    @staticmethod
    def _parts(problem: Problem, relation: Relation, elements: list, facts: list) -> None:
        if len(relation.objects) != 1:
            raise BindingError(f"{relation.subject!r} must divide exactly one side")
        side = relation.objects[0]
        for number in (1, 2):
            part = f"{side}.{relation.subject}.{number}"
            if not any(item.id == part for item in problem.elements):
                elements.append(Element(part, "part", triangle=problem.element(side).triangle))
            facts.append(Relation("part_of", part, (side,)))
