from dataclasses import dataclass

from geosolver.analysis.formal.vocabulary import Vocabulary
from geosolver.errors import FormalSyntaxError
from geosolver.model.facts import Quantity


@dataclass(frozen=True)
class RawReference:
    """A name in a record that is not yet checked against the entity dictionary."""
    kind: str
    placeholder: str
    position: int


@dataclass(frozen=True)
class RawEquation:
    lhs: tuple
    rhs: tuple


class SyntaxErrorHandler:
    """Called by the parser when a record does not match the grammar."""

    def __call__(self, token):
        if token is None:
            raise FormalSyntaxError("Unexpected end of record")
        raise FormalSyntaxError(f"Unexpected token {token.value!r}", token.lexpos)


class RecordActions:
    """Semantic actions of the record grammar. The grammar refers to them by name;
    each action computes the attribute of the left-hand side from the attributes of the right-hand side."""

    NAMES = ("equation", "start_sum", "append_term", "angle_reference", "segment_reference", "quantity", "number")

    def __init__(self, vocabulary: Vocabulary):
        self._vocabulary = vocabulary

    def as_dict(self) -> dict:
        return {name: getattr(self, name) for name in self.NAMES}

    def equation(self, p):
        p[0] = RawEquation(lhs=tuple(p[1]), rhs=tuple(p[3]))

    def start_sum(self, p):
        p[0] = [p[1]]

    def append_term(self, p):
        p[0] = p[1] + [p[3]]

    def angle_reference(self, p):
        p[0] = RawReference("angle", p[2], p.lexpos(2))

    def segment_reference(self, p):
        p[0] = RawReference("segment", p[1], p.lexpos(1))

    def quantity(self, p):
        p[0] = Quantity(float(p[1]), self._vocabulary.units[p[2]])

    def number(self, p):
        p[0] = Quantity(float(p[1]), None)
