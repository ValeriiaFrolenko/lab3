from dataclasses import dataclass

from lark import Transformer

from geosolver.analysis.formal.vocabulary import Vocabulary
from geosolver.model.facts import Equation, Negated, Product, Quantity, Quotient, Ratio, Root, Sum

PLUS = "+"


@dataclass(frozen=True)
class RawReference:
    """A name in a record that is not yet checked against the entity dictionary."""
    kind: str
    placeholder: str
    position: int


class RecordActions(Transformer):
    """Semantic actions of the record grammar: one method per rule or rule alias."""

    def __init__(self, vocabulary: Vocabulary):
        super().__init__()
        self._units = vocabulary.units

    def chain(self, sides):
        """a = b = c states two equations: a = b and b = c."""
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
        return RawReference(kind, str(token), token.start_pos)
