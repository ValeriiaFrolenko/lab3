from dataclasses import dataclass

from geosolver.analysis.formal.actions import RecordActions, raise_syntax_error
from geosolver.analysis.formal.language import RecordLanguage, load_language
from geosolver.analysis.formal.lexer import Lexer
from geosolver.analysis.formal.parser_builder import build_parser
from geosolver.analysis.formal.semantics import SemanticAnalyzer
from geosolver.analysis.formal.vocabulary import Vocabulary, load_vocabulary
from geosolver.errors import FormalSyntaxError


@dataclass(frozen=True)
class FormalResult:
    text: str  # input text with every record replaced by a marker
    equations: dict  # marker -> Equation


class FormalAnalyzer:
    """Finds formal records (equalities of sums of angles, segments and quantities) in a sentence,
    parses them with the record grammar and replaces them with markers for the next stage."""

    def __init__(self, entity_pattern: str, vocabulary: Vocabulary = None, language: RecordLanguage = None):
        self.vocabulary = vocabulary or load_vocabulary()
        language = language or load_language()
        self._lexer = Lexer(language.tokens, self.vocabulary.substitutions(entity_pattern))
        self._parser = build_parser(
            start=language.start,
            productions=language.productions,
            terminals=self._lexer.formal_types,
            actions=RecordActions(self.vocabulary).as_dict(),
            on_error=raise_syntax_error,
        )
        self._semantics = SemanticAnalyzer(self.vocabulary)

    def analyze(self, text: str, entities: dict) -> FormalResult:
        tokens = self._lexer.tokenize(text)
        found = [self._find_record(run, text, entities) for run in self._runs_with_equals(tokens)]
        pieces, equations, position = [], {}, 0
        for index, (start, end, equation) in enumerate(found, start=1):
            marker = self.vocabulary.record_marker_format.format(index=index)
            pieces.append(text[position:start])
            pieces.append(marker)
            equations[marker] = equation
            position = end
        pieces.append(text[position:])
        return FormalResult(text="".join(pieces), equations=equations)

    def _runs_with_equals(self, tokens: list):
        """Maximal groups of consecutive formal tokens that contain an equals sign."""
        run = []
        for token in tokens + [None]:
            if token is not None and token.type in self._lexer.formal_types:
                run.append(token)
                continue
            if any(item.type == "EQUALS" for item in run):
                yield run
            run = []

    def _find_record(self, run: list, text: str, entities: dict) -> tuple:
        """The record is the longest suffix of the run that the grammar accepts;
        the tokens before it belong to the surrounding prose."""
        first_error = None
        for offset in range(len(run)):
            try:
                raw = self._parser.parse(run[offset:])
            except FormalSyntaxError as error:
                first_error = first_error or error
                continue
            equation = self._semantics.resolve(raw, entities)
            last = run[-1]
            return run[offset].lexpos, last.lexpos + len(last.value), equation
        raise first_error
