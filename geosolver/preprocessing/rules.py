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
    """Language-specific preprocessing data. All natural-language strings come from the JSON file."""
    char_map: dict
    service_phrases: tuple
    symbol_words: dict
    homoglyphs: dict
    homoglyph_multi: re.Pattern
    homoglyph_single: re.Pattern
    entity_pattern: re.Pattern
    placeholder_format: str
    unit_symbol_pattern: re.Pattern
    unit_symbol_words: dict

    @classmethod
    def load(cls, path: Path = DEFAULT_RULES_FILE) -> "Rules":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        letters = "".join(data["homoglyphs"])
        longest = data["max_entity_length"]
        return cls(
            char_map=data["char_map"],
            service_phrases=cls._service_phrases(data),
            symbol_words=data["symbol_words"],
            homoglyphs=data["homoglyphs"],
            homoglyph_multi=re.compile(rf"(?<!\w)[A-Z{letters}]{{2,{longest}}}(?!\w)"),
            homoglyph_single=cls._single_letter_pattern(data, letters),
            entity_pattern=re.compile(rf"(?<!\w)[A-Z]{{1,{longest}}}(?!\w)"),
            placeholder_format=data["placeholder_format"],
            unit_symbol_pattern=cls._unit_pattern(data),
            unit_symbol_words=data["unit_symbols"],
        )

    @staticmethod
    def _service_phrases(data: dict) -> tuple:
        return tuple(
            ServicePhrase(re.compile(item["pattern"], re.IGNORECASE), item.get("capitalize_group"))
            for item in data["service_phrases"]
        )

    @staticmethod
    def _single_letter_pattern(data: dict, letters: str) -> re.Pattern:
        stems = "|".join(re.escape(stem) for stem in data["homoglyph_context_stems"])
        return re.compile(rf"(?P<context>(?i:\b(?:{stems})\w*)\s+)(?P<letter>[{letters}])(?!\w)")

    @staticmethod
    def _unit_pattern(data: dict) -> re.Pattern:
        symbols = "".join(re.escape(symbol) for symbol in data["unit_symbols"])
        return re.compile(rf"(?<=\d)\s*([{symbols}])")
