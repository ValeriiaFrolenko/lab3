"""Запис зв'язаної задачі короткими рядками.

`ProblemText` подає задачу так, щоб очікуваний результат тесту можна було записати одним рядком на
кожен факт. Це робить тести зв'язування читабельними: видно, що саме перевіряється, без
занурення в структуру класів.
"""

from geosolver.model.elements import Magnitude
from geosolver.model.facts import Equation, Quantity, Sum
from geosolver.model.statements import EquationFact, GroupRatio, Problem, Relation, ValueFact
class ProblemText:
    """Записує зв'язану задачу короткими рядками, щоб тест міг задати очікуваний результат одним рядком."""
    @classmethod
    def equations(cls, problem: Problem) -> set:
        return {cls._expression(fact.equation) for fact in problem.facts_of(EquationFact)}
    @staticmethod
    def relations(problem: Problem) -> set:
        return {(item.kind, item.subject, tuple(item.objects)) for item in problem.facts_of(Relation)}
    @staticmethod
    def values(problem: Problem) -> set:
        return {
            (item.magnitude.element, item.magnitude.measure, item.quantity.value, item.quantity.unit)
            for item in problem.facts_of(ValueFact)
        }
    @staticmethod
    def ratios(problem: Problem) -> set:
        return {(item.elements, item.parts) for item in problem.facts_of(GroupRatio)}
    @classmethod
    def _expression(cls, node) -> str:
        if isinstance(node, Equation):
            return f"{cls._expression(node.lhs)} = {cls._expression(node.rhs)}"
        if isinstance(node, Sum):
            return " + ".join(cls._expression(term) for term in node.terms)
        if isinstance(node, Magnitude):
            return f"{node.element}.{node.measure}"
        if isinstance(node, Quantity):
            return f"{node.value:g} {node.unit}"
        raise TypeError(node)
