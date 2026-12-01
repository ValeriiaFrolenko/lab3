from geosolver.model.statements import Problem, Relation
class ProblemIndex:
    """Quick questions about the relations of a bound problem."""
    EXTREMA = ("min_of", "max_of")
    def __init__(self, problem: Problem):
        self._problem = problem
    def relations(self, *kinds: str) -> list:
        """The relations of the given kinds with their positions among the facts."""
        return [(index, fact) for index, fact in enumerate(self._problem.facts)
                if isinstance(fact, Relation) and (not kinds or fact.kind in kinds)]
    def target(self, kind: str, subject: str) -> str | None:
        """The first object of the relation of this kind that has the given subject."""
        for _, relation in self.relations(kind):
            if relation.subject == subject:
                return relation.objects[0]
        return None
    def alias_subjects(self) -> set:
        """Elements that only name one of the others: the smaller part is one of the two parts."""
        return {relation.subject for _, relation in self.relations(*self.EXTREMA)}
    def of_kind(self, kind: str) -> list:
        return [element for element in self._problem.elements if element.kind == kind]
    def named(self, kind: str, name: str):
        for element in self.of_kind(kind):
            if element.name == name:
                return element
        return None
