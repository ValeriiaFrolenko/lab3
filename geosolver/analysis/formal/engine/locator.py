"""Пошук меж формальних записів у прозі.

Запис ніколи не скорочується, щоб його вдалося розібрати: межею є або проза, або два операнди,
що стоять поряд без оператора. Завдяки цьому справжні помилки в записі видно як помилку, а не
виправляються мовчки. Локатор також відхиляє випадки, де найімовірніша причина — пропущений
розділювач або невідома одиниця.
"""

import re
from dataclasses import dataclass

from geosolver.errors import FormalSyntaxError

FOLLOWING_WORD = re.compile(r"\s*\(?\s*([^\W\d_]+)")
OPERAND_END = frozenset({"name", "unit"})
OPERAND_START = frozenset({"name", "prefix"})
COEFFICIENT_TARGET = OPERAND_START


@dataclass(frozen=True)
class RecordSpan:
    """Межі одного запису в тексті та його значення, побудоване діями граматики."""

    start: int
    end: int
    value: object


class RecordLocator:
    """Знаходить записи в тексті задачі."""

    def __init__(self, table, parser, bare_number_followers):
        self._table = table
        self._parser = parser
        self._followers = frozenset(bare_number_followers)

    def locate(self, text: str) -> list:
        """Усі записи тексту в порядку появи."""
        spans = []
        for chunk in self._chunks(self._table.split(text)):
            if any(lexeme.spec.anchor for lexeme in chunk):
                spans.append(self._span_of(text, chunk))
        return spans

    def _chunks(self, lexemes: list):
        """Розбиває потік токенів на групи, кожна з яких може бути записом."""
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
        """Контекстний символ (двокрапка, тире) є формальним лише між двома формальними токенами."""
        kind = lexemes[index].kind
        if kind != "contextual":
            return kind is not None
        if index == 0 or index + 1 == len(lexemes):
            return False
        return all(lexemes[near].kind not in (None, "contextual") for near in (index - 1, index + 1))

    def _span_of(self, text: str, chunk: list) -> RecordSpan:
        """Межі запису й розібране значення."""
        start, end = chunk[0].start, chunk[-1].end
        self._reject_detached_coefficients(chunk)
        if chunk[-1].kind == "number":
            self._reject_unknown_unit(text, end)
        return RecordSpan(start, end, self._parser.parse(text, start, end))

    @staticmethod
    def _reject_detached_coefficients(chunk: list) -> None:
        """«2AB» — це добуток; у «= 5 AC =» найімовірніше бракує розділювача між двома записами."""
        for left, right in zip(chunk, chunk[1:]):
            if left.kind == "number" and right.kind in COEFFICIENT_TARGET and left.end != right.start:
                raise FormalSyntaxError("Ambiguous number before a name: separator missing?", right.start)

    def _reject_unknown_unit(self, text: str, end: int) -> None:
        """Число, після якого йде невідоме слово, — найімовірніше невідома одиниця."""
        following = FOLLOWING_WORD.match(text, end)
        if following and following.group(1).lower() not in self._followers:
            raise FormalSyntaxError(f"Unknown unit {following.group(1)!r}", following.start(1))
