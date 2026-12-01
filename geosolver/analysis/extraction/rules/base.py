"""Базовий клас правила видобування.

Правило описує одну граматичну конструкцію («висота до сторони», «кут між сторонами») і ніколи —
конкретну задачу. Йому доступні речення, згадки елементів у ньому та чернетка задачі, яку воно
доповнює.
"""

from abc import ABC, abstractmethod

from geosolver.analysis.extraction.conllu import Sentence, Token
from geosolver.analysis.extraction.draft import ProblemDraft


class ExtractionRule(ABC):
    """Одна граматична конструкція. Правило читає речення й записує зрозуміле в чернетку."""

    @abstractmethod
    def apply(self, sentence: Sentence, mentions: dict, draft: ProblemDraft) -> None:
        """mentions: позиція токена -> згадка."""

    @staticmethod
    def child_with_preposition(sentence: Sentence, token: Token, lemma: str) -> Token | None:
        """Дитина токена, до якої приєднано заданий прийменник."""
        for child in sentence.children(token):
            preposition = sentence.preposition(child)
            if preposition is not None and preposition.lemma == lemma:
                return child
        return None

    @staticmethod
    def mention_child(sentence: Sentence, token: Token, mentions: dict, relations: tuple, kinds) -> object:
        """Дитина токена, яка є згадкою потрібного виду й має потрібний зв'язок."""
        for child in sentence.children(token):
            mention = mentions.get(child.index)
            if mention is not None and child.relation in relations and mention.kind in kinds:
                return mention
        return None
