import re
from dataclasses import dataclass

from geosolver.errors import FormalSyntaxError

FOLLOWING_WORD = re.compile(r"\s*\(?\s*([^\W\d_]+)")
OPERAND_END = frozenset({"name", "unit"})
OPERAND_START = frozenset({"name", "prefix"})
COEFFICIENT_TARGET = OPERAND_START


@dataclass(frozen=True)
class RecordSpan:
    start: int
    end: int
    value: object  # whatever the transformer of the record language builds


class RecordLocator:
    """Finds records in prose. A record is never shortened to make it parse: its boundaries are prose,
    or two operands that stand next to each other without an operator."""

    def __init__(self, table, parser, bare_number_followers):
        self._table = table
        self._parser = parser
        self._followers = frozenset(bare_number_followers)

    def locate(self, text: str) -> list:
        spans = []
        for chunk in self._chunks(self._table.split(text)):
            if any(lexeme.spec.anchor for lexeme in chunk):
                spans.append(self._span_of(text, chunk))
        return spans

    def _chunks(self, lexemes: list):
        chunk = []
        for index, lexeme in enumerate(lexemes):
            if not self._is_formal(lexemes, index):
                if chunk:
                    yield chunk
                chunk = []
                continue
            if chunk and chunk[-1].kind in OPERAND_END and lexeme.kind in OPERAND_START:
                yield chunk
                chunk = []
            chunk.append(lexeme)
        if chunk:
            yield chunk

    @classmethod
    def _is_formal(cls, lexemes: list, index: int) -> bool:
        """A contextual symbol (a colon, a dash) is formal only between two formal lexemes."""
        kind = lexemes[index].kind
        if kind != "contextual":
            return kind is not None
        if index == 0 or index + 1 == len(lexemes):
            return False
        return all(lexemes[near].kind not in (None, "contextual") for near in (index - 1, index + 1))

    def _span_of(self, text: str, chunk: list) -> RecordSpan:
        start, end = chunk[0].start, chunk[-1].end
        self._reject_detached_coefficients(chunk)
        if chunk[-1].kind == "number":
            self._reject_unknown_unit(text, end)
        return RecordSpan(start, end, self._parser.parse(text, start, end))

    @staticmethod
    def _reject_detached_coefficients(chunk: list) -> None:
        """"2AB" is a product; in "= 5 AC =" a separator between two records is probably missing."""
        for left, right in zip(chunk, chunk[1:]):
            if left.kind == "number" and right.kind in COEFFICIENT_TARGET and left.end != right.start:
                raise FormalSyntaxError("Ambiguous number before a name: separator missing?", right.start)

    def _reject_unknown_unit(self, text: str, end: int) -> None:
        following = FOLLOWING_WORD.match(text, end)
        if following and following.group(1).lower() not in self._followers:
            raise FormalSyntaxError(f"Unknown unit {following.group(1)!r}", following.start(1))
