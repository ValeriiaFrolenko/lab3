import re
import unicodedata

from geosolver.preprocessing.rules import Rules

DECIMAL_COMMA = re.compile(r"(?<=\d),(?=\d)")
RATIO = re.compile(r"(?<=\d)\s*:\s*(?=\d)")
LETTER_COLON = re.compile(r"(?<=[^\W\d_]):(?=\S)")
DIGIT_BEFORE_LETTER = re.compile(r"(?<=\d)(?=[^\W\d_])")
SPACE_BEFORE_PUNCTUATION = re.compile(r"\s+([,.;!?)])")
SPACE_AFTER_BRACKET = re.compile(r"\(\s+")
WHITESPACE = re.compile(r"\s+")


def normalize_chars(text: str, rules: Rules) -> str:
    text = unicodedata.normalize("NFC", text)
    text = text.translate(str.maketrans(rules.char_map))
    text = WHITESPACE.sub(" ", text)
    return DECIMAL_COMMA.sub(".", text).strip()


def remove_service_phrases(text: str, rules: Rules) -> str:
    for phrase in rules.service_phrases:
        if phrase.capitalize_group:
            group = phrase.capitalize_group
            text = phrase.pattern.sub(lambda match: match.group(group).upper(), text)
        else:
            text = phrase.pattern.sub("", text)
    return text


def replace_symbols(text: str, rules: Rules) -> str:
    for symbol, word in rules.symbol_words.items():
        text = text.replace(symbol, word)
    return text


def replace_operators(text: str, rules: Rules) -> str:
    return rules.operator_pattern.sub(lambda match: f" {rules.operator_words[match.group(1)]} ", text)


def fix_spacing(text: str, rules: Rules) -> str:
    text = rules.unit_symbol_pattern.sub(lambda match: f" {rules.unit_symbol_words[match.group(1)]}", text)
    text = DIGIT_BEFORE_LETTER.sub(" ", text)
    text = RATIO.sub(" : ", text)
    text = LETTER_COLON.sub(": ", text)
    text = WHITESPACE.sub(" ", text)
    text = SPACE_BEFORE_PUNCTUATION.sub(r"\1", text)
    text = SPACE_AFTER_BRACKET.sub("(", text)
    return text.strip()