import re
from dataclasses import dataclass

from geosolver.analysis.formal.language import TokenSpec
from geosolver.errors import FormalSyntaxError

WHITESPACE = re.compile(r"\s*")


@dataclass
class Token:
    """Token in the form expected by the PLY parser (the parser may attach attributes to it)."""
    type: str
    value: str
    lexpos: int
    lineno: int = 1


class Lexer:
    """Table-driven lexer. Every token type is a regular expression from the table;
    when several expressions match at a position, the one listed first wins."""

    def __init__(self, specs, substitutions: dict):
        self.formal_types = frozenset(spec.type for spec in specs if spec.formal)
        alternatives = []
        for spec in specs:
            pattern = spec.pattern
            for name, value in substitutions.items():
                pattern = pattern.replace("{" + name + "}", value)
            alternatives.append(f"(?P<{spec.type}>{pattern})")
        self._pattern = re.compile("|".join(alternatives))

    def tokenize(self, text: str) -> list:
        tokens, position = [], 0
        while True:
            position = WHITESPACE.match(text, position).end()
            if position >= len(text):
                return tokens
            match = self._pattern.match(text, position)
            if match is None:
                raise FormalSyntaxError(f"Illegal character {text[position]!r}", position)
            tokens.append(Token(match.lastgroup, match.group(), position))
            position = match.end()
