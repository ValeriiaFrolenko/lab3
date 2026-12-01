"""Відношення «щодо»: сторони або кути трикутника відносяться як числа.

«Сторони відносяться як 2 : 3 : 4» задає пропорцію між трьома елементами, а не рівність. Правило
знаходить ланцюжок «число : число : число» і записує його як `GroupRatio` разом з елементами,
до яких він належить.
"""

from geosolver.analysis.extraction.conllu import Sentence, Token
from geosolver.analysis.extraction.draft import ProblemDraft
from geosolver.analysis.extraction.rules.base import ExtractionRule
from geosolver.errors import ExtractionError
from geosolver.model.statements import GroupRatio

COLON = ":"


class RatioRule(ExtractionRule):
    """«Сторони відносяться як 2 : 3 : 4»."""

    def apply(self, sentence: Sentence, mentions: dict, draft: ProblemDraft) -> None:
        for chain in self._chains(sentence):
            verb = self._verb(sentence, chain[0], draft)
            subject = self.mention_child(sentence, verb, mentions, ("nsubj",), ("side", "angle")) if verb else None
            if subject is None:
                raise ExtractionError("It is not clear which elements the ratio is about")
            numbers = chain[::2]
            ids = draft.ids(subject, len(numbers))
            draft.facts.append(GroupRatio(tuple(ids), tuple(float(item.form) for item in numbers)))
            draft.consume(verb, *chain)

    @staticmethod
    def _chains(sentence: Sentence) -> list:
        """Послідовності токенів «число : число : число»."""
        chains, index = [], 1
        while index <= len(sentence.tokens):
            chain = [sentence.at(index)]
            while (chain[0].upos == "NUM" and sentence.at(index + 1) and sentence.at(index + 1).form == COLON
                   and sentence.at(index + 2) and sentence.at(index + 2).upos == "NUM"):
                chain += [sentence.at(index + 1), sentence.at(index + 2)]
                index += 2
            if len(chain) > 1:
                chains.append(chain)
            index += 1
        return chains

    @staticmethod
    def _verb(sentence: Sentence, token: Token, draft: ProblemDraft) -> Token | None:
        """Дієслово «відносяться», до якого належить ланцюжок чисел."""
        seen = set()
        while token is not None and token.index not in seen:
            if token.lemma in draft.lexicon["ratio_verbs"]:
                return token
            seen.add(token.index)
            token = sentence.head_of(token)
        return None
