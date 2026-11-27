import json
import re
from dataclasses import dataclass
from pathlib import Path

DEFAULT_RULES_FILE = Path(__file__).parent / "resources" / "uk.json"
NAME_START = r"(?<![^\W\d_])"  # a digit before a name is a coefficient: 2BC
NAME_END = r"(?![^\W²])"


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
    digit_before_word: re.Pattern

    @classmethod
    def load(cls, path: Path = DEFAULT_RULES_FILE) -> "Rules":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(
            char_map=data["char_map"],
            service_phrases=cls._service_phrases(data),
            symbol_words=data["symbol_words"],
            homoglyphs=data["homoglyphs"],
            homoglyph_multi=cls._homoglyph_name_pattern(data),
            homoglyph_single=cls._single_letter_pattern(data),
            entity_pattern=cls._entity_pattern(data),
            placeholder_format=data["placeholder_format"],
            unit_symbol_pattern=cls._unit_pattern(data),
            unit_symbol_words=data["unit_symbols"],
            digit_before_word=cls._digit_before_word_pattern(data),
        )

    @staticmethod
    def _service_phrases(data: dict) -> tuple:
        return tuple(
            ServicePhrase(re.compile(item["pattern"], re.IGNORECASE), item.get("capitalize_group"))
            for item in data["service_phrases"]
        )

    @staticmethod
    def _homoglyph_name_pattern(data: dict) -> re.Pattern:
        """A name of several points, or a single point with an index."""
        letter = f"[A-Z{''.join(data['homoglyphs'])}]"
        index = f"[{data['point_index_characters']}]"
        longest = data["max_entity_length"]
        return re.compile(f"{NAME_START}(?:(?:{letter}{index}?){{2,{longest}}}|{letter}{index}){NAME_END}")

    @staticmethod
    def _entity_pattern(data: dict) -> re.Pattern:
        index = f"[{data['point_index_characters']}]"
        longest = data["max_entity_length"]
        prefix = re.escape(data["placeholder_format"].partition("{index}")[0])
        return re.compile(f"{NAME_START}(?!{prefix}\\d)(?:[A-Z]{index}?){{1,{longest}}}{NAME_END}")

    @staticmethod
    def _digit_before_word_pattern(data: dict) -> re.Pattern:
        """A coefficient stays attached to a placeholder, so "2AB" differs from "2 AB"."""
        prefix = re.escape(data["placeholder_format"].partition("{index}")[0])
        return re.compile(f"(?<=\\d)(?!{prefix}\\d)(?=[^\\W\\d_])")

    @staticmethod
    def _single_letter_pattern(data: dict) -> re.Pattern:
        letters = "".join(data["homoglyphs"])
        stems = "|".join(re.escape(stem) for stem in data["homoglyph_context_stems"])
        return re.compile(rf"(?P<context>(?i:\b(?:{stems})\w*)\s+)(?P<letter>[{letters}])(?!\w)")

    @staticmethod
    def _unit_pattern(data: dict) -> re.Pattern:
        symbols = "".join(re.escape(symbol) for symbol in data["unit_symbols"])
        return re.compile(rf"(?<=\d)\s*([{symbols}])")
