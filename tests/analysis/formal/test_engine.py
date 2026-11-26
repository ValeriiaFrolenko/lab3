import pytest

from geosolver.analysis.formal.language import Production, TokenSpec
from geosolver.analysis.formal.lexer import Lexer
from geosolver.analysis.formal.parser_builder import GrammarTableBuilder
from geosolver.errors import FormalSyntaxError, GrammarError

TOKENS = (
    TokenSpec("NUMBER", r"\d+", True),
    TokenSpec("PLUS", r"\+", True),
    TokenSpec("TIMES", r"\*", True),
    TokenSpec("WORD", r"\w+", False),
)


def raise_error(token):
    raise FormalSyntaxError("unexpected" if token is None else token.value, None if token is None else token.lexpos)


def calculator_actions():
    def total(p):
        p[0] = p[1] + p[3]

    def product(p):
        p[0] = p[1] * int(p[3])

    def pass_up(p):
        p[0] = p[1]

    def number(p):
        p[0] = int(p[1])

    return {"total": total, "product": product, "pass_up": pass_up, "number": number}


# Another grammar, given as data, runs on the same universal builder and parser.
CALCULATOR = (
    Production("expr", ("expr", "PLUS", "term"), "total"),
    Production("expr", ("term",), "pass_up"),
    Production("term", ("term", "TIMES", "NUMBER"), "product"),
    Production("term", ("NUMBER",), "number"),
)


def build(start, productions, terminals):
    return GrammarTableBuilder(terminals, calculator_actions(), raise_error).build(start, productions)


def parse_calculator(text):
    lexer = Lexer(TOKENS, {})
    parser = build("expr", CALCULATOR, lexer.formal_types)
    return parser.parse(lexer.tokenize(text))


def test_other_grammar_with_precedence_encoded_in_rules():
    assert parse_calculator("2 + 3 * 4") == 14


def test_lexer_priority_is_the_table_order():
    lexer = Lexer((TokenSpec("NUMBER", r"\d+", True), TokenSpec("WORD", r"\w+", False)), {})
    assert [(token.type, token.value) for token in lexer.tokenize("12 ab")] == [("NUMBER", "12"), ("WORD", "ab")]


def test_lexer_reports_position_of_illegal_character():
    lexer = Lexer((TokenSpec("NUMBER", r"\d+", True),), {})
    with pytest.raises(FormalSyntaxError, match="position 2"):
        lexer.tokenize("1 ?")


def test_syntax_error_has_position():
    with pytest.raises(FormalSyntaxError, match="position 4"):
        parse_calculator("1 + + 2")


def test_ambiguous_grammar_is_rejected():
    productions = (
        Production("expr", ("expr", "PLUS", "expr"), "total"),
        Production("expr", ("NUMBER",), "number"),
    )
    with pytest.raises(GrammarError, match="ambiguous"):
        build("expr", productions, {"NUMBER", "PLUS"})


def test_undefined_symbol_is_rejected():
    productions = (Production("expr", ("missing", "PLUS", "NUMBER"), "total"),)
    with pytest.raises(GrammarError, match="undefined symbol"):
        build("expr", productions, {"NUMBER", "PLUS"})


def test_missing_action_is_rejected():
    productions = (Production("expr", ("NUMBER",), "absent"),)
    with pytest.raises(GrammarError, match="absent"):
        build("expr", productions, {"NUMBER"})
