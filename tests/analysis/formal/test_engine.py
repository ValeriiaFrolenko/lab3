"""Рушій розбирає й інші мови записів, які відрізняються лише даними й діями.

Тут описано мову з одним оператором («перпендикулярно») і перевірено, що розбирач, локатор і
лексична таблиця працюють із нею без жодної зміни в коді. Якщо це так, мова записів справді
задана даними, а не вбудована.
"""
import pytest
from lark import Transformer

from geosolver.analysis.formal.engine.lexicon import LexicalTable, TokenSpec
from geosolver.analysis.formal.engine.locator import RecordLocator
from geosolver.analysis.formal.engine.parser import RecordParser
from geosolver.errors import GrammarError

PERPENDICULAR_TOKENS = (
    TokenSpec("name", r"[A-Z]{2}"),
    TokenSpec("operator", "\u22a5", anchor=True),
)


class PerpendicularActions(Transformer):
    def perpendicular(self, items):
        return ("perpendicular", str(items[0]), str(items[1]))


def locate(grammar, text):
    parser = RecordParser(grammar, "perpendicular", PerpendicularActions())
    locator = RecordLocator(LexicalTable(PERPENDICULAR_TOKENS, {}), parser, ())
    return [span.value for span in locator.locate(text)]


def test_language_without_an_equals_sign():
    grammar = 'perpendicular: NAME "\u22a5" NAME\nNAME: /[A-Z]{2}/\n%ignore " "'
    assert locate(grammar, "Відомо, що AB \u22a5 CD.") == [("perpendicular", "AB", "CD")]


def test_other_symbol_order_needs_no_change_of_actions():
    grammar = 'perpendicular: "\u22a5" NAME NAME\nNAME: /[A-Z]{2}/\n%ignore " "'
    parser = RecordParser(grammar, "perpendicular", PerpendicularActions())
    assert parser.parse("\u22a5 AB CD", 0, 7) == ("perpendicular", "AB", "CD")


@pytest.mark.parametrize("grammar", [
    'perpendicular: perpendicular "+" perpendicular | NAME\nNAME: "a"',
    'perpendicular: missing\nNAME: "a"',
], ids=["ambiguous", "undefined symbol"])
def test_defective_grammar_is_rejected(grammar):
    with pytest.raises(GrammarError):
        RecordParser(grammar, "perpendicular", PerpendicularActions())


def test_rule_without_an_action_is_rejected():
    with pytest.raises(GrammarError, match="other"):
        RecordParser('perpendicular: other\nother: "a"', "perpendicular", PerpendicularActions())
