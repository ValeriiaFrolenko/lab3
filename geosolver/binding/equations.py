from dataclasses import replace, is_dataclass
from geosolver.binding.names import NameKeys
from geosolver.binding.scope import ElementScope
from geosolver.binding.stage import BindingStage
from geosolver.model.facts import Reference
from geosolver.model.statements import EquationFact, Problem
from geosolver.ontology.schema import ElementSchema
class EquationTranslator(BindingStage):
    """Formal records refer to names. After this stage they refer to magnitudes of elements, so the solver
    never sees a name. This is the last stage that adds elements, and it runs after all the stages that
    merge them."""
    def __init__(self, schema: ElementSchema, keys: NameKeys):
        self._schema = schema
        self._keys = keys
    def apply(self, problem: Problem) -> Problem:
        scope = ElementScope(problem, self._schema, self._keys)
        facts = tuple(self._fact(scope, fact) for fact in problem.facts)
        return replace(problem, elements=tuple(scope.elements), facts=facts)
    def _fact(self, scope: ElementScope, fact):
        if isinstance(fact, EquationFact):
            return EquationFact(self._tree(scope, fact.equation))
        return fact
    def _tree(self, scope: ElementScope, node):
        if isinstance(node, Reference):
            return scope.magnitude(node)
        if isinstance(node, tuple):
            return tuple(self._tree(scope, item) for item in node)
        if is_dataclass(node):
            changes = {name: self._tree(scope, getattr(node, name)) for name in node.__dataclass_fields__}
            return replace(node, **changes)
        return node
