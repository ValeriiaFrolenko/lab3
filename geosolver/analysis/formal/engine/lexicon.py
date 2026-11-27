import re
from dataclasses import dataclass

WHITESPACE = re.compile(r"\s*")
PROSE = r"(?P<prose>\w+|[^\w\s])"


@dataclass(frozen=True)
class TokenSpec:
    kind: str  # "name", "number", "unit", "prefix", "operator" or "contextual"
    pattern: str
    anchor: bool = False  # a group of formal tokens is a record only if it contains an anchor


@dataclass(frozen=True)
class Lexeme:
    spec: TokenSpec | None  # None for prose
    start: int
    end: int

    @property
    def kind(self) -> str | None:
        return None if self.spec is None else self.spec.kind


class LexicalTable:
    """Splits a text into formal lexemes and prose. When several expressions match, the one listed first wins."""

    def __init__(self, specs, substitutions: dict):
        self._specs = {}
        alternatives = []
        for index, spec in enumerate(specs):
            pattern = spec.pattern
            for name, value in substitutions.items():
                pattern = pattern.replace("{" + name + "}", value)
            self._specs[f"t{index}"] = spec
            alternatives.append(f"(?P<t{index}>{pattern})")
        self._pattern = re.compile("|".join(alternatives + [PROSE]))

    def split(self, text: str) -> list:
        lexemes, position = [], 0
        while True:
            position = WHITESPACE.match(text, position).end()
            if position >= len(text):
                return lexemes
            match = self._pattern.match(text, position)
            lexemes.append(Lexeme(self._specs.get(match.lastgroup), position, match.end()))
            position = match.end()
