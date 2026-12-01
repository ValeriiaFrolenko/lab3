import re
import unicodedata

from geosolver.model.state import ProblemState
from geosolver.pipeline.step import PipelineStep
from geosolver.preprocessing.entity_registry import EntityRegistry
from geosolver.preprocessing.rules import Rules

WHITESPACE = re.compile(r"\s+")


class NormalizeCharacters(PipelineStep):
    """Unicode form, character variants, whitespace and decimal comma."""

    name = "normalize_characters"
    requires = frozenset({"text"})
    provides = frozenset({"text"})
    # Three or more numbers joined by commas are a list, so none of those commas is a decimal one.
    NUMBER_CHAIN = re.compile(r"(?<![\d.,])\d+(?:,\d+)+(?![\d])")

    def __init__(self, rules: Rules):
        self._translation = str.maketrans(rules.char_map)

    def apply(self, state: ProblemState) -> ProblemState:
        text = unicodedata.normalize("NFC", state.text).translate(self._translation)
        text = WHITESPACE.sub(" ", text)
        return state.with_values(text=self.NUMBER_CHAIN.sub(self._decimal, text).strip())

    @staticmethod
    def _decimal(match) -> str:
        number = match.group()
        return number.replace(",", ".") if number.count(",") == 1 else number


class RemoveServicePhrases(PipelineStep):
    """Removes phrases that only refer to the figure."""

    name = "remove_service_phrases"
    requires = frozenset({"text"})
    provides = frozenset({"text"})

    def __init__(self, rules: Rules):
        self._phrases = rules.service_phrases

    def apply(self, state: ProblemState) -> ProblemState:
        text = state.text
        for phrase in self._phrases:
            text = self._remove(phrase, text)
        return state.with_values(text=text)

    @staticmethod
    def _remove(phrase, text: str) -> str:
        if phrase.capitalize_group is None:
            return phrase.pattern.sub("", text)
        group = phrase.capitalize_group
        return phrase.pattern.sub(lambda match: match.group(group).upper(), text)


class ReplaceTriangleSigns(PipelineStep):
    """Writes the triangle signs as words."""

    name = "replace_triangle_signs"
    requires = frozenset({"text"})
    provides = frozenset({"text"})

    def __init__(self, rules: Rules):
        self._signs = rules.triangle_signs

    def apply(self, state: ProblemState) -> ProblemState:
        text = state.text
        return state.with_values(text=self._signs.pattern.sub(self._replace, text))

    def _replace(self, match) -> str:
        return self._signs.word_before(match.string[: match.start()])


class FixHomoglyphs(PipelineStep):
    """Cyrillic look-alike capitals in point and segment names become Latin letters."""

    name = "fix_homoglyphs"
    requires = frozenset({"text"})
    provides = frozenset({"text"})

    def __init__(self, rules: Rules):
        self._mapping = rules.homoglyphs
        self._multi = rules.homoglyph_multi
        self._single = rules.homoglyph_single
        self._list = rules.homoglyph_list
        self._conjunction = rules.latin_conjunction
        self._conjunction_word = rules.conjunction_word

    def apply(self, state: ProblemState) -> ProblemState:
        text = self._multi.sub(self._convert_name, state.text)
        text = self._single.sub(self._convert_letter, text)
        text = self._list.sub(self._convert_list, text)
        return state.with_values(text=self._conjunction.sub(self._convert_conjunction, text))

    def _convert_name(self, match) -> str:
        return "".join(self._mapping.get(char, char) for char in match.group())

    def _convert_letter(self, match) -> str:
        return match.group("context") + self._mapping[match.group("letter")]

    def _convert_list(self, match) -> str:
        """Conjunctions are lowercase, so mapping capitals touches the names only."""
        return match.group("context") + "".join(self._mapping.get(char, char) for char in match.group("items"))

    def _convert_conjunction(self, match) -> str:
        return match.group("left") + self._conjunction_word


class ExtractEntities(PipelineStep):
    """Replaces names of points, segments and angles with placeholders."""

    name = "extract_entities"
    requires = frozenset({"text"})
    provides = frozenset({"text", "entities"})

    def __init__(self, rules: Rules):
        self._pattern = rules.entity_pattern
        self._placeholder_format = rules.placeholder_format

    def apply(self, state: ProblemState) -> ProblemState:
        registry = EntityRegistry(self._placeholder_format)
        text = self._pattern.sub(lambda match: registry.register(match.group()), state.text)
        return state.with_values(text=text, entities=registry.snapshot())


class NormalizeUnits(PipelineStep):
    """Unit symbols become words and numbers are separated from the units written next to them."""

    name = "normalize_units"
    requires = frozenset({"text"})
    provides = frozenset({"text"})

    def __init__(self, rules: Rules):
        self._pattern = rules.unit_symbol_pattern
        self._words = rules.unit_symbol_words
        self._digit_before_word = rules.digit_before_word
        self._area_units = rules.area_units

    def apply(self, state: ProblemState) -> ProblemState:
        text = self._pattern.sub(lambda match: f" {self._words[match.group(1)]}", state.text)
        text = self._digit_before_word.sub(" ", text)
        for pattern, replacement in self._area_units:
            text = pattern.sub(replacement, text)
        return state.with_values(text=text)


class FixSpacing(PipelineStep):
    """Spaces around ratios and colons, none before closing punctuation."""

    name = "fix_spacing"
    requires = frozenset({"text"})
    provides = frozenset({"text"})
    RATIO = re.compile(r"(?<=\d)\s*:\s*(?=\d)")
    LETTER_COLON = re.compile(r"(?<=[^\W\d_]):(?=\S)")
    SPACE_BEFORE_PUNCTUATION = re.compile(r"\s+([,.;!?)])")
    SPACE_AFTER_BRACKET = re.compile(r"\(\s+")

    def apply(self, state: ProblemState) -> ProblemState:
        text = self.RATIO.sub(" : ", state.text)
        text = self.LETTER_COLON.sub(": ", text)
        text = WHITESPACE.sub(" ", text)
        text = self.SPACE_BEFORE_PUNCTUATION.sub(r"\1", text)
        text = self.SPACE_AFTER_BRACKET.sub("(", text)
        return state.with_values(text=text.strip())
