"""Кроки препроцесингу: підготовка «сирого» тексту до розбору.

Кожен крок — окремий `PipelineStep`, який змінює лише поле `text` (а `ExtractEntities` ще й
`entities`). Усі шаблони й слова задані даними в `resources/uk.json`, тому цей модуль не містить
жодної прив'язки до конкретної мови.
"""

import re
import unicodedata

from geosolver.model.state import ProblemState
from geosolver.pipeline.step import PipelineStep
from geosolver.preprocessing.entity_registry import EntityRegistry
from geosolver.preprocessing.rules import Rules

WHITESPACE = re.compile(r"\s+")


class NormalizeCharacters(PipelineStep):
    """Уніфікація символів, пробілів і десяткової коми."""

    name = "normalize_characters"
    requires = frozenset({"text"})
    provides = frozenset({"text"})
    # Три й більше чисел підряд через кому — це перелік, тож жодна з тих ком не десяткова.
    NUMBER_CHAIN = re.compile(r"(?<![\d.,])\d+(?:,\d+)+(?![\d])")

    def __init__(self, rules: Rules):
        self._translation = str.maketrans(rules.char_map)

    def apply(self, state: ProblemState) -> ProblemState:
        text = unicodedata.normalize("NFC", state.text).translate(self._translation)
        text = WHITESPACE.sub(" ", text)
        return state.with_values(text=self.NUMBER_CHAIN.sub(self._decimal, text).strip())

    @staticmethod
    def _decimal(match) -> str:
        """Одиничну кому між цифрами вважаємо десятковою; коми в переліку не чіпаємо."""
        number = match.group()
        return number.replace(",", ".") if number.count(",") == 1 else number


class RemoveServicePhrases(PipelineStep):
    """Прибирає фрази, які лише посилаються на рисунок: «(див. рисунок)», «На рисунку зображено»."""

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
        """Якщо фразу прибрано на початку речення, першу літеру наступного слова робимо великою."""
        group = phrase.capitalize_group
        if group is None:
            return phrase.pattern.sub(phrase.replacement, text)
        return phrase.pattern.sub(lambda match: match.group(group).upper(), text)


class ReplaceTriangleSigns(PipelineStep):
    """Пише знак трикутника △ словом «трикутник» у потрібному відмінку."""

    name = "replace_triangle_signs"
    requires = frozenset({"text"})
    provides = frozenset({"text"})

    def __init__(self, rules: Rules):
        self._signs = rules.triangle_signs

    def apply(self, state: ProblemState) -> ProblemState:
        text = state.text
        return state.with_values(text=self._signs.pattern.sub(self._replace, text))

    def _replace(self, match) -> str:
        """Відмінок обирається за текстом, який стоїть перед знаком."""
        return self._signs.word_before(match.string[: match.start()])


class FixHomoglyphs(PipelineStep):
    """Кириличні літери, схожі на латинські, у назвах точок стають латинськими."""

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
        """Назва з кількох літер: «АВС» → «ABC»."""
        return "".join(self._mapping.get(char, char) for char in match.group())

    def _convert_letter(self, match) -> str:
        """Одна літера після слова «кут», «точка», «вершина» тощо."""
        return match.group("context") + self._mapping[match.group("letter")]

    def _convert_list(self, match) -> str:
        """Список назв через кому й сполучник. Сполучники з маленької літери, тож зачіпаємо лише назви."""
        return match.group("context") + "".join(self._mapping.get(char, char) for char in match.group("items"))

    def _convert_conjunction(self, match) -> str:
        """Латинська «i» між двома назвами — це українське «і», набране не тією розкладкою."""
        return match.group("left") + self._conjunction_word


class ExtractEntities(PipelineStep):
    """Замінює назви точок, відрізків і кутів плейсхолдерами `ENT1`, `ENT2`…"""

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
    """Символи одиниць стають словами, а число відокремлюється від одиниці пробілом."""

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
    """Пробіли навколо відношень і двокрапок; перед закритими розділовими знаками пробілу немає."""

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
