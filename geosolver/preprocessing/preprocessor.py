from dataclasses import dataclass

from geosolver.preprocessing import entities, normalizer
from geosolver.preprocessing.rules import Rules, load_rules


@dataclass(frozen=True)
class PreprocessResult:
    text: str
    entities: dict  # placeholder -> original name


class Preprocessor:
    """Raw problem text -> text suitable for UDPipe plus the placeholder dictionary."""

    def __init__(self, rules: Rules = None):
        self.rules = rules or load_rules()

    def process(self, raw_text: str) -> PreprocessResult:
        rules = self.rules
        text = normalizer.normalize_chars(raw_text, rules)
        text = normalizer.remove_service_phrases(text, rules)
        text = normalizer.replace_symbols(text, rules)
        text = entities.fix_homoglyphs(text, rules)
        text, found = entities.extract_entities(text, rules)
        text = normalizer.replace_operators(text, rules)
        text = normalizer.fix_spacing(text, rules)
        return PreprocessResult(text=text, entities=found)