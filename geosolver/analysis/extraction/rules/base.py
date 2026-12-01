from abc import ABC, abstractmethod

from geosolver.analysis.extraction.conllu import Sentence, Token
from geosolver.analysis.extraction.draft import ProblemDraft


class ExtractionRule(ABC):
    """One grammatical construction. It reads a sentence and writes what it understood into the draft.
    A rule describes how something is said, never a particular problem."""

    @abstractmethod
    def apply(self, sentence: Sentence, mentions: dict, draft: ProblemDraft) -> None:
        """mentions: token index -> Mention."""

    @staticmethod
    def child_with_preposition(sentence: Sentence, token: Token, lemma: str) -> Token | None:
        for child in sentence.children(token):
            preposition = sentence.preposition(child)
            if preposition is not None and preposition.lemma == lemma:
                return child
        return None

    @staticmethod
    def mention_child(sentence: Sentence, token: Token, mentions: dict, relations: tuple, kinds) -> object:
        for child in sentence.children(token):
            mention = mentions.get(child.index)
            if mention is not None and child.relation in relations and mention.kind in kinds:
                return mention
        return None
