"""Значення, дане одразу для всіх елементів множини.

«Бічні сторони по 13 см» і «бічні сторони 13 см» кажуть одне й те саме: у рівнобедреного
бічних сторін рівно дві, тож число 13 стосується кожної з них. Скільки елементів позначає
іменник, підказує онтологія (`capacity`), а не список слів: «сторони» — три, «бічні сторони» —
дві, «діагоналі» — жодної.
"""

from geosolver.analysis.extraction.conllu import Sentence
from geosolver.analysis.extraction.draft import ProblemDraft
from geosolver.analysis.extraction.mentions import Mention
from geosolver.errors import ExtractionError


class EachValue:
    """Розкриває одне значення на кожен елемент, який позначає множинний іменник."""

    def __init__(self, draft: ProblemDraft):
        self._draft = draft

    def expand(self, sentence: Sentence, subjects: list, quantities: list) -> list:
        """Список значень, у якому кожному елементу множини дісталося своє число."""
        explicit = [item for item in quantities if item.each]
        if len(quantities) != 1 or len(subjects) != 1:
            if explicit:
                raise ExtractionError("It is not clear whom the value given for each element is meant for")
            return quantities
        size = self._size(subjects[0])
        if size is None:
            if explicit:
                raise ExtractionError(f"It is not known how many elements {subjects[0].token.form!r} denotes")
            return quantities
        if explicit:
            self._draft.consume(sentence.preposition(quantities[0].token))
        return quantities * size

    def _size(self, subject: Mention) -> int | None:
        """Скільки елементів позначає множинний іменник; None, якщо це не множина без числа."""
        if subject.count is not None or subject.kind is None or subject.measure is not None:
            return None
        size = self._draft.schema.capacity(subject.kind, subject.role)
        return size if size is not None and size >= 2 else None
