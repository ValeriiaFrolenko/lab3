"""Розбирач формальних записів на основі Lark.

Граматика задається текстом, а значення правил — окремим об'єктом дій. Розбирач будується як
LALR(1) у строгому режимі: конфлікти граматики виявляються одразу, а не перетворюються на
непередбачуваний розбір. Якщо для правила немає дії, це помилка граматики, а не мовчазний
пропуск.
"""

from lark import Lark, Transformer
from lark.exceptions import LarkError, UnexpectedInput

from geosolver.errors import FormalSyntaxError, GrammarError


class RecordParser:
    """Розбирач LALR(1) для граматики, заданої текстом. Значення правил задає об'єкт дій."""

    def __init__(self, grammar: str, start: str, transformer: Transformer):
        try:
            self._lark = Lark(grammar, start=start, parser="lalr", strict=True)
        except LarkError as error:
            raise GrammarError(str(error)) from error
        self._transformer = transformer
        self._check_actions()

    def parse(self, text: str, start: int, end: int):
        """Розбирає text[start:end]; позиції в помилках стосуються всього тексту."""
        try:
            tree = self._lark.parse(" " * start + text[start:end])
        except UnexpectedInput as error:
            raise FormalSyntaxError(
                f"Cannot parse record {text[start:end]!r}", error.pos_in_stream) from error
        return self._transformer.transform(tree)

    def _check_actions(self) -> None:
        """Кожне правило граматики мусить мати семантичну дію."""
        names = {str(rule.alias or rule.origin.name) for rule in self._lark.rules}
        missing = sorted(
            name for name in names if not name.startswith("_") and not hasattr(self._transformer, name))
        if missing:
            raise GrammarError(f"No semantic action for rules: {', '.join(missing)}")
