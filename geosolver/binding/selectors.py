"""Розкриття уточнень «менший», «найбільший», «другий».

«Менший катет» — це один із кількох порівнюваних елементів. Якщо задача дає їхні розміри
(значення або відношення), елемент замінюється на обраний. Якщо не дає, вибір лишається
відкритим і записується як відношення `min_of`/`max_of`, з яким працює розв'язувач: він
перевірить кожен варіант і відкине ті, що суперечать умові.
"""

from geosolver.binding.numbers import ComparableNumbers
from geosolver.binding.stage import BindingStage
from geosolver.errors import BindingError
from geosolver.model.elements import Element
from geosolver.model.statements import Problem, Relation
from geosolver.ontology.schema import ElementSchema


class SelectorResolver(BindingStage):
    """«Менший катет», «найбільша сторона»: елемент замінюється обраним або лишається відношенням."""

    def __init__(self, schema: ElementSchema):
        self._schema = schema

    def apply(self, problem: Problem) -> Problem:
        mapping, relations = {}, []
        for element in problem.elements:
            mode = self._schema.selector_mode(element.selector) if element.selector else None
            if mode in ("min", "max"):
                self._choose(problem, element, mode, mapping, relations)
        return problem.remapped(mapping).with_added(facts=tuple(relations))

    def _choose(self, problem: Problem, element: Element, mode: str, mapping: dict, relations: list) -> None:
        """Обирає крайній елемент, якщо розміри відомі, інакше записує відношення."""
        peers = self._peers(problem, element)
        if len(peers) < 2:
            raise BindingError(f"{element.id!r} ({element.selector}) has nothing to be compared with")
        numbers = ComparableNumbers(problem).of(peers, self._schema.measures(element.kind)[0])
        if numbers is None:
            relations.append(Relation(f"{mode}_of", element.id, tuple(peers)))
        else:
            mapping[element.id] = self._extreme(element, mode, numbers)

    @staticmethod
    def _extreme(element: Element, mode: str, numbers: dict) -> str:
        """Єдиний елемент із найменшим або найбільшим розміром."""
        target = (min if mode == "min" else max)(numbers.values())
        winners = [item for item, number in numbers.items() if number == target]
        if len(winners) != 1:
            raise BindingError(f"{element.id!r} ({element.selector}): several elements are equal, none is chosen")
        return winners[0]

    def _peers(self, problem: Problem, element: Element) -> list:
        """Елементи, з якими цей можна порівнювати: той самий вид, трикутник і батько."""
        parent = self._parent(problem, element)
        return [
            other.id for other in problem.elements
            if other.id != element.id and other.selector is None
            and (other.kind, other.triangle) == (element.kind, element.triangle)
            and (element.role is None or other.role == element.role)
            and self._parent(problem, other) == parent
        ]

    @staticmethod
    def _parent(problem: Problem, element: Element) -> tuple | None:
        """Сторона, частиною якої є елемент; None для елементів, що не є частинами."""
        for relation in problem.facts_of(Relation):
            if relation.kind == "part_of" and relation.subject == element.id:
                return relation.objects
        return None
