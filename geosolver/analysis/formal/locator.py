from dataclasses import dataclass

from geosolver.analysis.formal.lexer import Lexer
from geosolver.analysis.formal.parser_builder import TableParser
from geosolver.analysis.formal.semantics import SemanticAnalyzer
from geosolver.errors import FormalSyntaxError
from geosolver.model.entities import EntityTable
from geosolver.model.facts import Equation


@dataclass(frozen=True)
class RecordSpan:
    start: int
    end: int
    equation: Equation


class RecordLocator:
    """Finds formal records in a sentence: groups of formal tokens with an equals sign that the grammar accepts."""

    def __init__(self, lexer: Lexer, parser: TableParser, semantics: SemanticAnalyzer):
        self._lexer = lexer
        self._parser = parser
        self._semantics = semantics

    def locate(self, text: str, entities: EntityTable) -> list:
        tokens = self._lexer.tokenize(text)
        return [self._span_of(run, entities) for run in self._runs_with_equals(tokens)]

    def _runs_with_equals(self, tokens: list):
        run = []
        for token in tokens + [None]:
            if token is not None and token.type in self._lexer.formal_types:
                run.append(token)
                continue
            if any(item.type == "EQUALS" for item in run):
                yield run
            run = []

    def _span_of(self, run: list, entities: EntityTable) -> RecordSpan:
        """The record is the longest suffix of the run that the grammar accepts;
        the tokens before it belong to the surrounding prose."""
        first_error = None
        for offset in range(len(run)):
            try:
                raw = self._parser.parse(run[offset:])
            except FormalSyntaxError as error:
                first_error = first_error or error
                continue
            last = run[-1]
            return RecordSpan(run[offset].lexpos, last.lexpos + len(last.value),
                              self._semantics.resolve(raw, entities))
        raise first_error
