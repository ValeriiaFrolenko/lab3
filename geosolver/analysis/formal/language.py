import json
from dataclasses import dataclass
from pathlib import Path

DEFAULT_LANGUAGE_FILE = Path(__file__).parent / "resources" / "record_language.json"


@dataclass(frozen=True)
class TokenSpec:
    type: str
    pattern: str
    formal: bool  # formal tokens are fed to the parser, the others only separate records from prose


@dataclass(frozen=True)
class Production:
    lhs: str
    rhs: tuple
    action: str  # name of the semantic action


@dataclass(frozen=True)
class RecordLanguage:
    """Lexical table and grammar of formal records, both given as data."""
    tokens: tuple
    start: str
    productions: tuple

    @classmethod
    def load(cls, path: Path = DEFAULT_LANGUAGE_FILE) -> "RecordLanguage":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        grammar = data["grammar"]
        return cls(
            tokens=tuple(TokenSpec(item["type"], item["pattern"], item["formal"]) for item in data["tokens"]),
            start=grammar["start"],
            productions=tuple(
                Production(item["lhs"], tuple(item["rhs"]), item["action"]) for item in grammar["productions"]
            ),
        )
