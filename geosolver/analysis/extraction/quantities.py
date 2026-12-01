"""Числа з одиницями та їх групування.

Одна умова часто дає кілька чисел одразу: «сторони 13, 14 і 15 см», «бічні сторони по 13 см»,
«дві сторони 5 см і 7 см». Цей модуль збирає такі числа, приписує одиницю кожному (навіть якщо
вона написана один раз у кінці переліку) і групує їх за словом, до якого вони належать.
"""

from dataclasses import dataclass

from geosolver.analysis.extraction.conllu import Sentence, Token
from geosolver.analysis.extraction.lexicon import Lexicon
from geosolver.errors import ExtractionError


@dataclass(frozen=True)
class FoundQuantity:
    """Число з одиницею. Токен одиниці — той, який UDPipe зв'язав із рештою речення."""

    number: Token
    token: Token
    value: float
    unit: str
    each: bool = False  # «по 13 см»: значення належить кожному елементу множини


class QuantityGroups:
    """Знаходить числа з одиницями й групує ті, які одна умова подає разом."""

    SAME_CLAUSE = ("conj", "obj", "nsubj", "appos")

    def __init__(self, lexicon: Lexicon):
        self._lexicon = lexicon

    def find(self, sentence: Sentence) -> dict:
        """Позиція токена одиниці -> знайдене число."""
        found = {}
        for number in sentence.tokens:
            unit_token = sentence.at(number.index + 1)
            unit = self._lexicon.unit_of(unit_token.form) if unit_token else None
            if number.upos != "NUM" or unit is None:
                continue
            preposition = sentence.preposition(unit_token)
            each = preposition is not None and preposition.lemma in self._lexicon["distributive_prepositions"]
            if preposition is not None and not each:
                continue
            found[unit_token.index] = FoundQuantity(number, unit_token, self._value(number), unit, each)
        self._share_units(sentence, found)
        return found

    def _share_units(self, sentence: Sentence, found: dict) -> None:
        """«13, 14 і 15 см»: одиниця, написана один раз після переліку, належить кожному числу.
        Число без власної одиниці бере одиницю в найближчого числа праворуч."""
        links = self._lexicon["enumeration_links"]
        for carrier in [item for item in found.values() if not item.each]:
            position = carrier.number.index
            while True:
                before = position - 1
                while sentence.at(before) is not None and sentence.at(before).form in links:
                    before -= 1
                previous = sentence.at(before)
                if before == position - 1 or previous is None or previous.upos != "NUM" or self._has_unit(sentence, previous):
                    break
                found[previous.index] = FoundQuantity(previous, carrier.token, self._value(previous), carrier.unit)
                position = previous.index

    def _has_unit(self, sentence: Sentence, number: Token) -> bool:
        """Чи має це число власну одиницю одразу після себе."""
        following = sentence.at(number.index + 1)
        return following is not None and self._lexicon.unit_of(following.form) is not None

    def group(self, sentence: Sentence, found: dict) -> dict:
        """Позиція слова, до якого належать числа -> числа в порядку тексту."""
        groups = {}
        for index in sorted(found):
            predicate = self._predicate(sentence, found[index].token, found)
            groups.setdefault(predicate.index, []).append(found[index])
        return groups

    def _predicate(self, sentence: Sentence, token: Token, found: dict) -> Token:
        """Слово, до якого належить число: сам іменник, якщо число стоїть одразу після нього
        («висота — 21 см»), інакше дієслово, від якого воно залежить."""
        adjacent = self._adjacent_noun(sentence, token, found)
        if adjacent is not None:
            return adjacent
        seen = set()
        while token.index not in seen:
            seen.add(token.index)
            if self._has_own_subject(sentence, token, found):
                return token
            head = sentence.head_of(token)
            if head is None:
                return token
            if head.index not in found or token.relation not in self.SAME_CLAUSE:
                return head
            token = head
        raise ExtractionError("The dependency tree has a cycle")

    def _adjacent_noun(self, sentence: Sentence, token: Token, found: dict) -> Token | None:
        """«З основою 10 см і бічною стороною 13 см»: UDPipe може приєднати обидва числа до першого
        іменника. Якщо в дереві стоїть один іменник-елемент, а перед числом — інший, число міряє
        той іменник, після якого воно стоїть."""
        elements = self._lexicon["elements"]
        head = sentence.head_of(token)
        before = sentence.at(found[token.index].number.index - 1)
        if head is None or before is None or before.index == head.index:
            return None
        return before if head.lemma in elements and before.lemma in elements else None

    @staticmethod
    def _has_own_subject(sentence: Sentence, token: Token, found: dict) -> bool:
        """Чи має це слово власний підмет (який не є числом)."""
        return any(child.relation == "nsubj" and child.index not in found for child in sentence.children(token))

    @staticmethod
    def _value(number: Token) -> float:
        try:
            return float(number.form)
        except ValueError:
            raise ExtractionError(f"{number.form!r} is not a number") from None
