from geosolver.analysis.extraction.conllu import Sentence, Token
from geosolver.analysis.extraction.draft import ProblemDraft
from geosolver.analysis.extraction.mentions import Mention
from geosolver.analysis.extraction.quantities import QuantityGroups
from geosolver.analysis.extraction.referents import Referents
from geosolver.analysis.extraction.rules.base import ExtractionRule
from geosolver.analysis.extraction.rules.each import EachValue
from geosolver.errors import ExtractionError
from geosolver.model.facts import Quantity
from geosolver.model.statements import ValueFact


class ValueRule(ExtractionRule):
    """"Two sides and the angle between them are 5 cm, 7 cm and 60 degrees": subjects get the values
    of their clause in text order. The numbers of both must match exactly."""

    def __init__(self, groups: QuantityGroups, reference_units: dict):
        self._groups = groups
        self._reference_units = reference_units

    def apply(self, sentence: Sentence, mentions: dict, draft: ProblemDraft) -> None:
        found = self._groups.find(sentence)
        for index, quantities in self._groups.group(sentence, found).items():
            predicate = sentence.at(index)
            subjects = self._subjects(sentence, predicate, mentions, found, draft)
            described = [item.token.index for item in subjects] == [predicate.index]
            quantities = EachValue(draft).expand(sentence, subjects, quantities)
            magnitudes = self._distribute(sentence, subjects, mentions, len(quantities), draft)
            for magnitude, quantity in zip(magnitudes, quantities):
                self._check_unit(magnitude, quantity.unit)
                draft.facts.append(ValueFact(magnitude, Quantity(quantity.value, quantity.unit)))
                draft.consume(quantity.number, quantity.token)
            if index not in found and not described:
                self._verb(predicate, draft)
            if described:
                self._possession(sentence, predicate, draft)

    @staticmethod
    def _possession(sentence: Sentence, noun: Token, draft: ProblemDraft) -> None:
        """"The triangle has the side 14 cm": the verb only says that the value belongs to the noun."""
        head = sentence.head_of(noun)
        if head is not None and head.lemma in draft.lexicon["value_verbs"] and noun.relation in ("obj", "nsubj"):
            draft.consume(head)

    @staticmethod
    def _verb(predicate: Token, draft: ProblemDraft) -> None:
        if predicate.lemma not in draft.lexicon["value_verbs"]:
            raise ExtractionError(f"Do not understand what {predicate.form!r} says about the numbers")
        draft.consume(predicate)

    def _subjects(self, sentence, predicate, mentions: dict, found: dict, draft: ProblemDraft) -> list:
        referents = Referents(draft)
        queue = [child for child in sentence.children(predicate)
                 if child.relation in ("nsubj", "obj") and child.index not in found]
        subjects = {}
        while queue:
            token = queue.pop(0)
            mention = referents.of(sentence, token, mentions)
            if mention is not None:
                subjects[token.index] = mention
                queue += [child for child in sentence.children(token) if child.relation == "conj"]
        if not subjects:
            subjects = self._described_noun(sentence, predicate, mentions, referents)
        if not subjects:
            raise ExtractionError(f"Nothing in the clause of {predicate.form!r} can have the given values")
        return [subjects[position] for position in sorted(subjects)]

    @staticmethod
    def _described_noun(sentence, predicate: Token, mentions: dict, referents: Referents) -> dict:
        """\"a side 9 cm\", \"with the base 4 cm\": the quantity stands right after the noun it measures,
        so the noun is the only subject and the clause has no verb."""
        mention = referents.of(sentence, predicate, mentions)
        return {} if mention is None else {predicate.index: mention}

    @staticmethod
    def _distribute(sentence, subjects: list, mentions: dict, total: int, draft: ProblemDraft) -> list:
        """At most one subject may be a plural without a number: it takes the values that are left."""
        open_ones = [item for item in subjects if item.count is None]
        rest = total - sum(item.count for item in subjects if item.count is not None)
        if len(open_ones) > 1 or (open_ones and rest < 2) or (not open_ones and rest != 0):
            words = [item.token.form for item in subjects]
            raise ExtractionError(f"Cannot match {total} values to {words}")
        magnitudes = []
        for item in subjects:
            size = rest if item.count is None else item.count
            magnitudes += draft.magnitudes(sentence, item, mentions, None if item.measure else size)
        return magnitudes

    def _check_unit(self, magnitude, unit: str) -> None:
        kind = {"degrees": "angle", "area": "area", "perimeter": "perimeter"}.get(magnitude.measure, "segment")
        if unit not in self._reference_units[kind]:
            raise ExtractionError(f"{magnitude.measure} cannot be measured in {unit!r}")
