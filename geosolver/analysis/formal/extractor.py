from dataclasses import dataclass

from geosolver.analysis.formal.actions import RecordActions, SyntaxErrorHandler
from geosolver.analysis.formal.language import RecordLanguage
from geosolver.analysis.formal.lexer import Lexer
from geosolver.analysis.formal.locator import RecordLocator
from geosolver.analysis.formal.masker import MarkerMasker
from geosolver.analysis.formal.parser_builder import GrammarTableBuilder
from geosolver.analysis.formal.semantics import SemanticAnalyzer
from geosolver.analysis.formal.vocabulary import Vocabulary
from geosolver.model.entities import EntityTable


@dataclass(frozen=True)
class FormalResult:
    text: str  # input text with every record replaced by a marker
    equations: dict  # marker -> Equation


class FormalRecordExtractor:
    """Finds formal records, parses them with the record grammar and masks them in the text."""

    def __init__(self, entity_pattern: str, vocabulary: Vocabulary = None, language: RecordLanguage = None):
        vocabulary = vocabulary or Vocabulary.load()
        language = language or RecordLanguage.load()
        lexer = Lexer(language.tokens, vocabulary.substitutions(entity_pattern))
        builder = GrammarTableBuilder(lexer.formal_types, RecordActions(vocabulary).as_dict(), SyntaxErrorHandler())
        parser = builder.build(language.start, language.productions)
        self._locator = RecordLocator(lexer, parser, SemanticAnalyzer(vocabulary))
        self._masker = MarkerMasker(vocabulary.record_marker_format)

    def extract(self, text: str, entities: EntityTable) -> FormalResult:
        spans = self._locator.locate(text, entities)
        masked_text, equations = self._masker.mask(text, spans)
        return FormalResult(text=masked_text, equations=equations)
