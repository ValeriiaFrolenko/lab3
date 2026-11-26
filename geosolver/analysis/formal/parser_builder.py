import ply.yacc as yacc

from geosolver.errors import GrammarError


class TokenStream:
    """Gives a prepared token list to the PLY parser through the interface it expects."""

    def __init__(self, tokens):
        self._tokens = iter(tokens)

    def token(self):
        return next(self._tokens, None)

    def input(self, data):
        pass


class TableParser:
    """Universal LR parser: knows nothing about the grammar, works only from the table built for it."""

    def __init__(self, parser):
        self._parser = parser

    def parse(self, tokens: list):
        return self._parser.parse(lexer=TokenStream(tokens))


class GrammarTableBuilder:
    """Builds an LALR(1) table for a grammar given as data and returns a parser that works from that table.
    A defective grammar (undefined symbols, unused rules, conflicts, missing actions) raises GrammarError."""

    def __init__(self, terminals, actions: dict, on_error):
        self._terminals = list(terminals)
        self._actions = actions
        self._on_error = on_error

    def build(self, start: str, productions) -> TableParser:
        grammar = self._grammar(start, productions)
        self._reject_defects(grammar)
        table = yacc.LRGeneratedTable(grammar, "LALR", yacc.NullLogger())
        self._reject_conflicts(table)
        table.bind_callables(self._actions)
        return TableParser(yacc.LRParser(table, self._on_error))

    def _grammar(self, start: str, productions):
        grammar = yacc.Grammar(self._terminals)
        for index, production in enumerate(productions, start=1):
            self._add(grammar, index, production)
        try:
            grammar.set_start(start)
        except yacc.GrammarError as error:
            raise GrammarError(str(error)) from error
        return grammar

    def _add(self, grammar, index: int, production) -> None:
        if production.action not in self._actions:
            raise GrammarError(f"No semantic action named {production.action!r} for rule {index}")
        try:
            grammar.add_production(production.lhs, list(production.rhs), production.action, "grammar", index)
        except yacc.GrammarError as error:
            raise GrammarError(str(error)) from error

    @staticmethod
    def _reject_defects(grammar) -> None:
        problems = [f"undefined symbol {name!r} (rule {line})" for name, line in grammar.undefined_symbols()]
        problems += [f"unused token {name!r}" for name in grammar.unused_terminals()]
        problems += [f"unused rule {production}" for production in grammar.unused_rules()]
        problems += [f"rule {name!r} never terminates" for name in grammar.infinite_cycles()]
        if problems:
            raise GrammarError("; ".join(problems))

    @staticmethod
    def _reject_conflicts(table) -> None:
        conflicts = len(table.sr_conflicts) + len(table.rr_conflicts)
        if conflicts:
            raise GrammarError(f"The grammar is ambiguous: {conflicts} LALR(1) conflict(s)")
