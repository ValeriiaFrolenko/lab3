import json
from dataclasses import dataclass
from pathlib import Path

from geosolver.analysis.formal.engine.lexicon import TokenSpec

RESOURCES = Path(__file__).parent / "resources"


@dataclass(frozen=True)
class RecordLanguage:
    """Grammar and lexical table of formal records, both given as data."""
    grammar: str
    start: str
    tokens: tuple
    bare_number_followers: tuple

    @classmethod
    def load(cls, grammar_path: Path = RESOURCES / "records_uk.lark",
             lexicon_path: Path = RESOURCES / "record_lexicon_uk.json") -> "RecordLanguage":
        lexicon = json.loads(Path(lexicon_path).read_text(encoding="utf-8"))
        return cls(
            grammar=Path(grammar_path).read_text(encoding="utf-8"),
            start=lexicon["start"],
            tokens=tuple(TokenSpec(**item) for item in lexicon["tokens"]),
            bare_number_followers=tuple(lexicon["bare_number_followers"]),
        )

    def grammar_with(self, substitutions: dict) -> str:
        grammar = self.grammar
        for name, value in substitutions.items():
            grammar = grammar.replace("{" + name + "}", value)
        return grammar
