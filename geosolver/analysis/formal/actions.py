"""Семантичні дії граматики записів.

Кожне правило граматики має метод із тим самим іменем. Метод будує вузол виразу: суму, добуток,
відношення, число з одиницею. Назви тут ще сирі (`RawReference`) — перевірить їх семантичний
аналіз, коли буде відомо, що цей плейсхолдер означає.
"""

from dataclasses import dataclass

from lark import Transformer

from geosolver.analysis.formal.vocabulary import Vocabulary
from geosolver.model.facts import Equation, Negated, Product, Quantity, Quotient, Ratio, Root, Sum

PLUS = "+"


@dataclass(frozen=True)
class RawReference:
    """Назва в записі, ще не звірена зі словником назв."""

    kind: str
    placeholder: str
    position: int


class RecordActions(Transformer):
    """Семантичні дії граматики записів: по одному методу на правило або його псевдонім."""

    def __init__(self, vocabulary: Vocabulary):
        super().__init__()
        self._units = vocabulary.units

    def chain(self, sides):
        """`a = b = c` задає два рівняння: `a = b` і `b = c`."""
        return tuple(Equation(left, right) for left, right in zip(sides, sides[1:]))

    def ratio(self, parts):
        return parts[0] if len(parts) == 1 else Ratio(tuple(parts))

    def sum(self, items):
        terms = [items[0]]
        for sign, term in zip(items[1::2], items[2::2]):
            terms.append(term if sign == PLUS else Negated(term))
        return terms[0] if len(terms) == 1 else Sum(tuple(terms))

    def single(self, items):
        return items[0]

    def times(self, items):
        return Product((items[0], items[1]))

    def quotient(self, items):
        return Quotient(items[0], items[1])

    def plain(self, items):
        return items[0]

    def number(self, items):
        return Quantity(float(items[0]), None)

    def quantity(self, items):
        return Quantity(float(items[0]), self._units[str(items[1])])

    def scaled(self, items):
        return Product((Quantity(float(items[0]), None), items[1]))

    def scaled_quantity(self, items):
        return Product((Quantity(float(items[0]), self._units[str(items[2])]), items[1]))

    def angle(self, items):
        return self._reference("angle", items[0])

    def segment(self, items):
        return self._reference("segment", items[0])

    def root(self, items):
        return Root(float(items[0]))

    @staticmethod
    def _reference(kind: str, token) -> RawReference:
        """Сире посилання на назву разом із позицією — для зрозумілих повідомлень про помилки."""
        return RawReference(kind, str(token), token.start_pos)
