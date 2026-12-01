"""Збирач фактів: розмітка UDPipe та формальні записи стають задачею.

`FactExtractor` проганяє кожне правило над кожним реченням у заданому порядку й наприкінці
перевіряє покриття. Він ніколи не вгадує: якщо текст зрозумілий не повністю, це помилка
видобування, а не привід підставити щось навмання.
"""

from geosolver.analysis.extraction.conllu import ConlluReader
from geosolver.analysis.extraction.coverage import CoverageCheck
from geosolver.analysis.extraction.draft import ProblemDraft
from geosolver.analysis.extraction.lexicon import Lexicon
from geosolver.analysis.extraction.mentions import MentionFinder
from geosolver.errors import ExtractionError
from geosolver.model.entities import EntityTable
from geosolver.model.statements import EquationFact, Problem
from geosolver.ontology.schema import ElementSchema


class FactExtractor:
    """Перетворює дерева залежностей і формальні записи на `Problem`."""

    def __init__(self, lexicon: Lexicon, schema: ElementSchema, rules: tuple):
        """Правила виконуються в заданому порядку, кожне над усіма реченнями."""
        self._lexicon = lexicon
        self._schema = schema
        self._rules = rules
        self._reader = ConlluReader()

    def extract(self, conllu: str, entities: EntityTable, equations: dict) -> Problem:
        """Створює задачу з розмітки CoNLL-U, таблиці назв і знайдених формальних записів."""
        sentences = self._reader.read(conllu)
        if not sentences:
            raise ExtractionError("UDPipe returned no sentences")
        finder = MentionFinder(self._lexicon, entities.names)
        mentions = [finder.find(sentence) for sentence in sentences]
        draft = ProblemDraft(self._lexicon, self._schema, entities.names)
        for rule in self._rules:
            for sentence, found in zip(sentences, mentions):
                rule.apply(sentence, found, draft)
        CoverageCheck(frozenset(equations)).check(sentences, mentions, draft)
        return self._problem(draft, equations)

    @staticmethod
    def _problem(draft: ProblemDraft, equations: dict) -> Problem:
        """Запит мусить бути рівно один; інакше задача неоднозначна."""
        if len(draft.queries) != 1:
            raise ExtractionError(f"Exactly one thing to find is expected, found {len(draft.queries)}")
        records = [EquationFact(equation) for group in equations.values() for equation in group]
        return Problem(draft.elements(), tuple(records + draft.facts), draft.queries[0])
