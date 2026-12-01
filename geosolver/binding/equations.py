"""Переклад формальних записів із назв у виміри елементів.

Формальний запис (`AB = BC`) посилається на назви. Після цього етапу він посилається на виміри
елементів, тож розв'язувач ніколи не бачить назв. Це останній етап, який додає елементи, і він
виконується після всіх етапів, які елементи зливають.
"""

from dataclasses import is_dataclass, replace

from geosolver.binding.names import NameKeys
from geosolver.binding.scope import ElementScope
from geosolver.binding.stage import BindingStage
from geosolver.model.facts import Reference
from geosolver.model.statements import EquationFact, Problem
from geosolver.ontology.schema import ElementSchema


class EquationTranslator(BindingStage):
    """Замінює назви у формальних записах на виміри елементів."""

    def __init__(self, schema: ElementSchema, keys: NameKeys):
        self._schema = schema
        self._keys = keys

    def apply(self, problem: Problem) -> Problem:
        scope = ElementScope(problem, self._schema, self._keys)
        facts = tuple(self._fact(scope, fact) for fact in problem.facts)
        return replace(problem, elements=tuple(scope.elements), facts=facts)

    def _fact(self, scope: ElementScope, fact):
        """Перекладає лише записи-рівняння; інші твердження вже посилаються на елементи."""
        if isinstance(fact, EquationFact):
            return EquationFact(self._tree(scope, fact.equation))
        return fact

    def _tree(self, scope: ElementScope, node):
        """Рекурсивно перекладає дерево виразу, замінюючи назви на виміри."""
        if isinstance(node, Reference):
            return scope.magnitude(node)
        if isinstance(node, tuple):
            return tuple(self._tree(scope, item) for item in node)
        if is_dataclass(node):
            changes = {name: self._tree(scope, getattr(node, name)) for name in node.__dataclass_fields__}
            return replace(node, **changes)
        return node
