"""Пошук формальних записів у тексті задачі, перевірка їхнього змісту й маскування.

`FormalRecordExtractor` збирає три частини: локатор знаходить межі записів, семантичний аналіз
перетворює їх на рівняння з перевіркою значень, маскувальник замінює їх маркерами.
`FormalExtractorBuilder` складає цей ланцюжок; шаблон назв точок стає відомий лише під час
виконання, тож розбирач будується пізніше.
"""

from dataclasses import dataclass

from geosolver.analysis.formal.engine.lexicon import LexicalTable
from geosolver.analysis.formal.engine.locator import RecordLocator
from geosolver.analysis.formal.engine.parser import RecordParser
from geosolver.analysis.formal.language import RecordLanguage
from geosolver.analysis.formal.masker import MarkerMasker
from geosolver.analysis.formal.semantics import SemanticAnalyzer
from geosolver.analysis.formal.vocabulary import Vocabulary
from geosolver.model.entities import EntityTable


@dataclass(frozen=True)
class FormalResult:
    """Результат вилучення: текст із маркерами замість записів і таблиця «маркер → рівняння»."""

    text: str
    equations: dict


class FormalRecordExtractor:
    """Знаходить формальні записи, перевіряє їхній зміст і маскує їх у тексті."""

    def __init__(self, locator: RecordLocator, semantics: SemanticAnalyzer, masker: MarkerMasker):
        self._locator = locator
        self._semantics = semantics
        self._masker = masker

    def extract(self, text: str, entities: EntityTable) -> FormalResult:
        """Усі записи тексту, перевірені й замасковані."""
        records = [
            (span.start, span.end, self._semantics.resolve(span.value, entities))
            for span in self._locator.locate(text)
        ]
        masked_text, equations = self._masker.mask(text, records)
        return FormalResult(text=masked_text, equations=equations)


class FormalExtractorBuilder:
    """Будує вилучник для мови записів. Шаблон назв точок стає відомий лише під час виконання."""

    def __init__(self, language: RecordLanguage, vocabulary: Vocabulary, actions, semantics: SemanticAnalyzer):
        self._language = language
        self._vocabulary = vocabulary
        self._actions = actions
        self._semantics = semantics

    def build(self, entity_pattern: str) -> FormalRecordExtractor:
        """Готовий вилучник для конкретного шаблону назв."""
        substitutions = self._vocabulary.substitutions(entity_pattern)
        parser = RecordParser(self._language.grammar_with(substitutions), self._language.start, self._actions)
        table = LexicalTable(self._language.tokens, substitutions)
        locator = RecordLocator(table, parser, self._language.bare_number_followers)
        masker = MarkerMasker(self._vocabulary.record_marker_format)
        return FormalRecordExtractor(locator, self._semantics, masker)
