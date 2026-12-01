"""Перевірки, яким мусить відповідати кожне читання задачі.

Ці умови виконуються незалежно від чисел: дві сторони — це дві різні сторони трикутника, катет
не може бути гіпотенузою, кут між двома сторонами стоїть при їхній спільній вершині. Читання, які
їх не виконують, відкидаються ще до розв'язування.
"""

from geosolver.model.elements import Element
from geosolver.ontology.ontology import Ontology
from geosolver.ontology.slots import Slots
from geosolver.solving.index import ProblemIndex
from geosolver.solving.layout import Layout
from geosolver.solving.names import NameResolver


class LayoutConstraints:
    """Що мусить виконувати читання задачі незалежно від чисел."""

    def __init__(self, problem, ontology: Ontology):
        self._problem = problem
        self._variables = ontology.variables
        self._index = ProblemIndex(problem)
        self._relations = [item for _, item in self._index.relations("between", "adjacent_to", "part_of", "opposite_to")]

    def holds(self, layout: Layout) -> bool:
        """Чи проходить читання всі перевірки."""
        return self._distinct(layout) and self._roles(layout) and all(self._relation(item, layout) for item in self._relations)

    def _distinct(self, layout: Layout) -> bool:
        """Два елементи одного виду не можуть стояти на тому самому місці."""
        groups = {}
        for element in self._problem.elements:
            token, group = layout.slot(element.id), self._group(element, layout)
            if token is not None and group is not None:
                groups.setdefault(group, []).append(token)
        return all(len(tokens) == len(set(tokens)) for tokens in groups.values())

    @staticmethod
    def _group(element: Element, layout: Layout):
        """Група, у якій елемент мусить бути єдиним; половина кута ні з чим не конкурує."""
        if NameResolver.is_half(element, layout.vertices(element.triangle)):
            return None
        return element.triangle, element.kind, element.role == "exterior"

    def _roles(self, layout: Layout) -> bool:
        """Елемент стоїть лише там, де дозволяє його роль."""
        for element in self._problem.elements:
            allowed = self._variables.role_slots(element.role)
            token = layout.slot(element.id)
            if allowed is not None and token is not None and token not in allowed:
                return False
        return True

    @staticmethod
    def _relation(relation, layout: Layout) -> bool:
        """Чи виконується відношення в цьому читанні."""
        tokens = [layout.slot(item) for item in (relation.subject,) + tuple(relation.objects)]
        if None in tokens:
            return True
        subject, objects = tokens[0], tokens[1:]
        if relation.kind == "part_of":
            return subject[0] == objects[0]
        if relation.kind == "adjacent_to":
            return subject in Slots.endpoints(objects[0])
        if relation.kind == "opposite_to":
            return Slots.opposite(subject) == objects[0] or Slots.opposite(objects[0]) == subject
        return len(set(objects)) == 2 and subject == next(char for char in Slots.SIDES if char not in objects).upper()
