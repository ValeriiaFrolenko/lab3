"""Швидкі запити до відношень зв'язаної задачі.

Розв'язувачу часто треба відповісти на одне питання: «до якої сторони проведено цю медіану»,
«з чим цей кут суміжний», «який елемент позначає назва». `ProblemIndex` відповідає, не будуючи
нічого зайвого.
"""

from geosolver.model.statements import Problem, Relation


class ProblemIndex:
    """Швидкі запити до відношень зв'язаної задачі."""

    EXTREMA = ("min_of", "max_of")

    def __init__(self, problem: Problem):
        self._problem = problem

    def relations(self, *kinds: str) -> list:
        """Відношення заданих видів разом із їхніми позиціями серед фактів."""
        return [(index, fact) for index, fact in enumerate(self._problem.facts)
                if isinstance(fact, Relation) and (not kinds or fact.kind in kinds)]

    def target(self, kind: str, subject: str) -> str | None:
        """Перший об'єкт відношення цього виду для заданого суб'єкта."""
        for _, relation in self.relations(kind):
            if relation.subject == subject:
                return relation.objects[0]
        return None

    def alias_subjects(self) -> set:
        """Елементи, які лише називають інший: менша частина — одна з двох частин."""
        return {relation.subject for _, relation in self.relations(*self.EXTREMA)}

    def of_kind(self, kind: str) -> list:
        """Усі елементи цього виду."""
        return [element for element in self._problem.elements if element.kind == kind]

    def named(self, kind: str, name: str):
        """Елемент цього виду з такою назвою."""
        for element in self.of_kind(kind):
            if element.name == name:
                return element
        return None
