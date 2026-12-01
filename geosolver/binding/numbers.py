"""Розміри елементів, які задача дає прямо.

Щоб обрати «менший з відрізків», потрібно знати розміри елементів. Вони можуть бути задані
частинами відношення («сторони 2 : 3 : 4») або значеннями («перша — 5 см, друга — 7 см»).
"""

from geosolver.errors import BindingError
from geosolver.model.statements import GroupRatio, Problem, ValueFact


class ComparableNumbers:
    """Розміри елементів, які задача задає прямо: частини відношення або наведені значення."""

    def __init__(self, problem: Problem):
        self._groups = problem.facts_of(GroupRatio)
        self._values = problem.facts_of(ValueFact)

    def of(self, ids: list, measure: str) -> dict | None:
        """Число для кожного елемента, або None, якщо задача дає не всі."""
        for group in self._groups:
            if set(ids) <= set(group.elements):
                return {item: group.parts[group.elements.index(item)] for item in ids}
        known = {fact.magnitude.element: fact.quantity for fact in self._values if fact.magnitude.measure == measure}
        if not all(item in known for item in ids):
            return None
        if len({known[item].unit for item in ids}) > 1:
            raise BindingError(f"Cannot compare values in different units: {sorted(ids)}")
        return {item: known[item].value for item in ids}
