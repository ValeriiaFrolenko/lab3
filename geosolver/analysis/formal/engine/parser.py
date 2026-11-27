from lark import Lark, Transformer
from lark.exceptions import LarkError, UnexpectedInput

from geosolver.errors import FormalSyntaxError, GrammarError


class RecordParser:
    """LALR(1) parser for a grammar given as text. Rule meanings come from the transformer."""

    def __init__(self, grammar: str, start: str, transformer: Transformer):
        try:
            self._lark = Lark(grammar, start=start, parser="lalr", strict=True)
        except LarkError as error:
            raise GrammarError(str(error)) from error
        self._transformer = transformer
        self._check_actions()

    def parse(self, text: str, start: int, end: int):
        """Parses text[start:end]; error positions refer to the whole text."""
        try:
            tree = self._lark.parse(" " * start + text[start:end])
        except UnexpectedInput as error:
            raise FormalSyntaxError(
                f"Cannot parse record {text[start:end]!r}", error.pos_in_stream) from error
        return self._transformer.transform(tree)

    def _check_actions(self) -> None:
        names = {str(rule.alias or rule.origin.name) for rule in self._lark.rules}
        missing = sorted(
            name for name in names if not name.startswith("_") and not hasattr(self._transformer, name))
        if missing:
            raise GrammarError(f"No semantic action for rules: {', '.join(missing)}")
