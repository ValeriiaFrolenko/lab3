from geosolver.binding.stage import BindingStage
from geosolver.errors import BindingError
from geosolver.model.elements import Pointer
from geosolver.model.statements import Construction, GroupRatio, Problem, Relation, TriangleClass, ValueFact
from geosolver.ontology.ontology import Ontology
from geosolver.ontology.schema import ElementSchema
class VocabularyCheck(BindingStage):
    """The first stage: everything the text says must be said in the words of the taxonomy."""
    def __init__(self, schema: ElementSchema):
        self._schema = schema
    def apply(self, problem: Problem) -> Problem:
        for element in problem.elements:
            self._schema.check_element(element.kind, element.role, element.selector)
        magnitudes = [fact.magnitude for fact in problem.facts_of(ValueFact)] + [problem.query.magnitude]
        for magnitude in magnitudes:
            self._schema.check_measure(problem.element(magnitude.element).kind, magnitude.measure)
        return problem
class ConsistencyCheck(BindingStage):
    """The last stage: the bound problem must not contradict the taxonomy or itself."""
    def __init__(self, ontology: Ontology):
        self._classes = ontology.classes
        self._schema = ontology.schema
    def apply(self, problem: Problem) -> Problem:
        self._relations(problem)
        self._roles(problem)
        self._sides(problem)
        self._groups(problem)
        self._constructions(problem)
        return problem
    def _relations(self, problem: Problem) -> None:
        for relation in problem.facts_of(Relation):
            if any(isinstance(item, Pointer) for item in relation.objects):
                raise BindingError(f"{relation.kind} of {relation.subject!r} still has an unresolved pointer")
            kinds = tuple(problem.element(item).kind for item in relation.objects)
            if not self._schema.relation(relation.kind).accepts(problem.element(relation.subject).kind, kinds):
                raise BindingError(
                    f"{relation.kind}({relation.subject}, {list(relation.objects)}) does not fit the taxonomy"
                )
    def _declared(self, problem: Problem) -> dict:
        """Every class of every triangle with the classes it inherits; incompatible classes are rejected."""
        declared = {}
        for fact in problem.facts_of(TriangleClass):
            if problem.element(fact.triangle).kind != "triangle":
                raise BindingError(f"{fact.triangle!r} is not a triangle")
            declared.setdefault(fact.triangle, set()).add(fact.concept)
        return {name: self._classes.check_compatible(concepts) for name, concepts in declared.items()}
    def _roles(self, problem: Problem) -> None:
        declared = self._declared(problem)
        for element in problem.elements:
            required = self._schema.required_class(element.kind, element.role)
            if required and required not in declared.get(element.triangle, frozenset()):
                raise BindingError(f"{element.id!r} is a {element.role}, but the triangle is not {required}")
    def _sides(self, problem: Problem) -> None:
        for triangle in {element.triangle for element in problem.elements}:
            sides = [item for item in problem.elements if item.kind == "side" and item.triangle == triangle]
            if len(sides) > self._schema.triangle_sides:
                raise BindingError(f"Triangle {triangle!r} has {len(sides)} different sides: {[s.id for s in sides]}")
    @staticmethod
    def _groups(problem: Problem) -> None:
        for group in problem.facts_of(GroupRatio):
            kinds = {problem.element(item).kind for item in group.elements}
            wrong_size = len(group.elements) != len(group.parts) or len(group.parts) < 2
            if wrong_size or min(group.parts) <= 0 or len(kinds) != 1:
                raise BindingError(f"A ratio {group.parts} does not fit the elements {list(group.elements)}")
    def _constructions(self, problem: Problem) -> None:
        for item in problem.facts_of(Construction):
            source_kind = self._schema.construction_source(item.kind)
            if (problem.element(item.triangle).kind, problem.element(item.source).kind) != ("triangle", source_kind):
                raise BindingError(f"{item.kind}: {item.triangle!r} and {item.source!r} must be triangles")
