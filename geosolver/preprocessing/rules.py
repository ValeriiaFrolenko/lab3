import json
import re
from dataclasses import dataclass
from pathlib import Path

DEFAULT_RULES_FILE = Path(__file__).parent / "resources" / "uk.json"


@dataclass(frozen=True)
class ServicePhrase:
    pattern: re.Pattern
    capitalize_group: str | None


@dataclass(frozen=True)
class Rules:
    char_map: dict
    service_phrases: tuple
    symbol_words: dict
    homoglyphs: dict
    homoglyph_multi: re.Pattern
    homoglyph_single: re.Pattern
    entity_pattern: re.Pattern
    placeholder_format: str
    operator_pattern: re.Pattern
    operator_words: dict
    unit_symbol_pattern: re.Pattern
    unit_symbol_words: dict


def load_rules(path: Path = DEFAULT_RULES_FILE) -> Rules:
    """Load language-specific preprocessing data. All natural-language strings live in the JSON file."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    homoglyphs = data["homoglyphs"]
    letters = "".join(homoglyphs)
    max_length = data["max_entity_length"]
    stems = "|".join(re.escape(stem) for stem in data["homoglyph_context_stems"])
    operators = "|".join(re.escape(symbol) for symbol in data["operator_words"])
    unit_symbols = "".join(re.escape(symbol) for symbol in data["unit_symbols"])
    return Rules(
        char_map=data["char_map"],
        service_phrases=tuple(
            ServicePhrase(re.compile(item["pattern"], re.IGNORECASE), item.get("capitalize_group"))
            for item in data["service_phrases"]
        ),
        symbol_words=data["symbol_words"],
        homoglyphs=homoglyphs,
        homoglyph_multi=re.compile(rf"(?<!\w)[A-Z{letters}]{{2,{max_length}}}(?!\w)"),
        homoglyph_single=re.compile(
            rf"(?P<context>(?i:\b(?:{stems})\w*)\s+)(?P<letter>[{letters}])(?!\w)"
        ),
        entity_pattern=re.compile(rf"(?<!\w)[A-Z]{{1,{max_length}}}(?!\w)"),
        placeholder_format=data["placeholder_format"],
        operator_pattern=re.compile(rf"\s*({operators})\s*"),
        operator_words=data["operator_words"],
        unit_symbol_pattern=re.compile(rf"(?<=\d)\s*([{unit_symbols}])"),
        unit_symbol_words=data["unit_symbols"],
    )