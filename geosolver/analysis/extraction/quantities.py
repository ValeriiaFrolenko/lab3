from dataclasses import dataclass

from geosolver.analysis.extraction.conllu import Sentence, Token
from geosolver.analysis.extraction.lexicon import Lexicon
from geosolver.errors import ExtractionError


@dataclass(frozen=True)
class FoundQuantity:
    """A number followed by a unit. The unit token is the one UDPipe links to the rest of the sentence."""
    number: Token
    token: Token
    value: float
    unit: str
    each: bool = False  # "by 13 cm": the value belongs to every element of the plural noun


class QuantityGroups:
    """Finds the numbers with units and groups those that one clause states together."""

    SAME_CLAUSE = ("conj", "obj", "nsubj", "appos")

    def __init__(self, lexicon: Lexicon):
        self._lexicon = lexicon

    def find(self, sentence: Sentence) -> dict:
        """unit token index -> FoundQuantity"""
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
        """"13, 14 and 15 cm": the unit written once after an enumeration belongs to every number of it.
        A number without a unit of its own takes the unit of the number that follows it."""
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
        following = sentence.at(number.index + 1)
        return following is not None and self._lexicon.unit_of(following.form) is not None

    def group(self, sentence: Sentence, found: dict) -> dict:
        """predicate token index -> quantities in text order"""
        groups = {}
        for index in sorted(found):
            predicate = self._predicate(sentence, found[index].token, found)
            groups.setdefault(predicate.index, []).append(found[index])
        return groups

    def _predicate(self, sentence: Sentence, token: Token, found: dict) -> Token:
        """The word whose subjects the quantity describes: the quantity itself when it has its own
        subject ("the altitude - 21 cm"), otherwise the verb it depends on."""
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
        """"With the base 10 cm and the lateral side 13 cm": UDPipe may hang both numbers on the first
        noun. When the tree names one element noun and another one stands right before the number,
        the number measures the noun it follows."""
        elements = self._lexicon["elements"]
        head = sentence.head_of(token)
        before = sentence.at(found[token.index].number.index - 1)
        if head is None or before is None or before.index == head.index:
            return None
        return before if head.lemma in elements and before.lemma in elements else None

    @staticmethod
    def _has_own_subject(sentence: Sentence, token: Token, found: dict) -> bool:
        return any(child.relation == "nsubj" and child.index not in found for child in sentence.children(token))

    @staticmethod
    def _value(number: Token) -> float:
        try:
            return float(number.form)
        except ValueError:
            raise ExtractionError(f"{number.form!r} is not a number") from None
