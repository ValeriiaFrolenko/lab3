from geosolver.errors import BindingError
from geosolver.model.statements import GroupRatio, Problem, ValueFact
class ComparableNumbers:
    """Sizes of elements that the problem states directly: the parts of a ratio or the given values."""
    def __init__(self, problem: Problem):
        self._groups = problem.facts_of(GroupRatio)
        self._values = problem.facts_of(ValueFact)
    def of(self, ids: list, measure: str) -> dict | None:
        """Number for every id, or None when the problem does not give them all."""
        for group in self._groups:
            if set(ids) <= set(group.elements):
                return {item: group.parts[group.elements.index(item)] for item in ids}
        known = {fact.magnitude.element: fact.quantity for fact in self._values if fact.magnitude.measure == measure}
        if not all(item in known for item in ids):
            return None
        if len({known[item].unit for item in ids}) > 1:
            raise BindingError(f"Cannot compare values in different units: {sorted(ids)}")
        return {item: known[item].value for item in ids}
