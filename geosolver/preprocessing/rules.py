"""Правила препроцесингу, завантажені з файлу даних.

Модуль не містить жодного українського слова: усе, що залежить від мови (службові фрази,
символи, пари «кирилична літера → латинська», одиниці), береться з `resources/uk.json`.
Щоб додати іншу мову, достатньо нового файлу даних — код лишається тим самим.
"""

import json
import re
from dataclasses import dataclass
from pathlib import Path

DEFAULT_RULES_FILE = Path(__file__).parent / "resources" / "uk.json"
NAME_START = r"(?<![^\W\d_])"  # цифра перед назвою — це коефіцієнт: 2BC
NAME_END = r"(?![^\W²])"


@dataclass(frozen=True)
class ServicePhrase:
    """Фраза без геометричного змісту: її видаляють або замінюють звичайним формулюванням того самого
    прохання. Якщо задано `capitalize_group`, фразу видаляють, а літера, що за нею йде, стає першою
    літерою речення; `replacement` призначений для фраз, які не ламають решту речення."""

    pattern: re.Pattern
    capitalize_group: str | None
    replacement: str


@dataclass(frozen=True)
class SignForm:
    """Слово, яким замінюється знак трикутника, якщо текст перед знаком відповідає шаблону."""

    before: re.Pattern
    word: str


@dataclass(frozen=True)
class TriangleSigns:
    """Знак трикутника стає словом у тому відмінку, якого вимагає контекст: місцевий після прийменника
    місця, родовий після «площа/периметр» або після назв сторін. Перемагає перша форма, яка підійшла;
    якщо не підійшла жодна, береться форма за замовчуванням (називний). Перелік контекстів за
    природою неповний."""

    pattern: re.Pattern
    default: str
    forms: tuple

    @classmethod
    def load(cls, data: dict) -> "TriangleSigns":
        symbols = "".join(re.escape(symbol) for symbol in data["symbols"])
        forms = tuple(SignForm(re.compile(item["before"]), item["word"]) for item in data["forms"])
        return cls(re.compile(f"[{symbols}]"), data["default"], forms)

    def word_before(self, text: str) -> str:
        """Слово для знака, дивлячись на текст перед ним."""
        for form in self.forms:
            if form.before.search(text):
                return form.word
        return self.default


@dataclass(frozen=True)
class Rules:
    """Мовно-залежні дані препроцесингу. Усі рядки природної мови беруться з файлу JSON."""

    char_map: dict
    service_phrases: tuple
    triangle_signs: TriangleSigns
    latin_conjunction: re.Pattern
    conjunction_word: str
    homoglyphs: dict
    homoglyph_multi: re.Pattern
    homoglyph_single: re.Pattern
    homoglyph_list: re.Pattern
    area_units: tuple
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
            triangle_signs=TriangleSigns.load(data["triangle_signs"]),
            latin_conjunction=cls._conjunction_pattern(data),
            conjunction_word=data["conjunction"]["word"],
            homoglyphs=data["homoglyphs"],
            homoglyph_multi=cls._homoglyph_name_pattern(data),
            homoglyph_single=cls._single_letter_pattern(data),
            homoglyph_list=cls._letter_list_pattern(data),
            area_units=tuple((re.compile(item["pattern"]), item["replacement"]) for item in data["area_units"]),
            entity_pattern=cls._entity_pattern(data),
            placeholder_format=data["placeholder_format"],
            unit_symbol_pattern=cls._unit_pattern(data),
            unit_symbol_words=data["unit_symbols"],
            digit_before_word=cls._digit_before_word_pattern(data),
        )

    @staticmethod
    def _service_phrases(data: dict) -> tuple:
        return tuple(
            ServicePhrase(
                re.compile(item["pattern"], re.IGNORECASE), item.get("capitalize_group"), item.get("replacement", "")
            )
            for item in data["service_phrases"]
        )

    @staticmethod
    def _homoglyph_name_pattern(data: dict) -> re.Pattern:
        """Назва з кількох точок або одна точка з індексом."""
        letter = f"[A-Z{''.join(data['homoglyphs'])}]"
        index = f"[{data['point_index_characters']}]"
        longest = data["max_entity_length"]
        return re.compile(f"{NAME_START}(?:(?:{letter}{index}?){{2,{longest}}}|{letter}{index}){NAME_END}")

    @staticmethod
    def _entity_pattern(data: dict) -> re.Pattern:
        """Шаблон назви після того, як кириличні літери вже замінені латинськими."""
        index = f"[{data['point_index_characters']}]"
        longest = data["max_entity_length"]
        prefix = re.escape(data["placeholder_format"].partition("{index}")[0])
        return re.compile(f"{NAME_START}(?!{prefix}\\d)(?:[A-Z]{index}?){{1,{longest}}}{NAME_END}")

    @staticmethod
    def _digit_before_word_pattern(data: dict) -> re.Pattern:
        """Коефіцієнт лишається приклеєним до плейсхолдера, тому «2AB» відрізняється від «2 AB»."""
        prefix = re.escape(data["placeholder_format"].partition("{index}")[0])
        return re.compile(f"(?<=\\d)(?!{prefix}\\d)(?=[^\\W\\d_])")

    @staticmethod
    def _conjunction_pattern(data: dict) -> re.Pattern:
        """Самотня латинська «i» між двома назвами — це український сполучник, набраний не тією розкладкою."""
        letter = f"[A-Z{''.join(data['homoglyphs'])}]"
        index = f"[{data['point_index_characters']}]"
        name = f"{NAME_START}(?:{letter}{index}?){{1,{data['max_entity_length']}}}"
        latin = re.escape(data["conjunction"]["latin"])
        return re.compile(f"(?P<left>{name}\\s+){latin}(?=\\s+{name}{NAME_END})")

    @staticmethod
    def _context(data: dict) -> str:
        """Геометричне слово, після якого стоїть пробіл, або знак кута з необов'язковим пробілом."""
        stems = "|".join(re.escape(stem) for stem in data["homoglyph_context_stems"])
        signs = "".join(re.escape(sign) for sign in data["homoglyph_context_signs"])
        return rf"(?:(?i:\b(?:{stems})\w*)\s+|[{signs}]\s*)"

    @classmethod
    def _single_letter_pattern(cls, data: dict) -> re.Pattern:
        letters = "".join(data["homoglyphs"])
        return re.compile(rf"(?P<context>{cls._context(data)})(?P<letter>[{letters}])(?!\w)")

    @classmethod
    def _letter_list_pattern(cls, data: dict) -> re.Pattern:
        """«Точки A, B і C»: зараховується лише перелік, закритий сполучником, щоб велика літера
        прийменника, яка стоїть просто після коми, не стала точкою."""
        name = rf"(?:[A-Z{''.join(data['homoglyphs'])}][{data['point_index_characters']}]?){{1,{data['max_entity_length']}}}"
        joined = "|".join(re.escape(word) for word in data["list_conjunctions"])
        items = rf"{name}(?:\s*,\s*{name})*\s+(?:{joined})\s+{name}(?!\w)"
        return re.compile(rf"(?P<context>{cls._context(data)})(?P<items>{items})")

    @staticmethod
    def _unit_pattern(data: dict) -> re.Pattern:
        """Символ одиниці, записаний одразу після числа."""
        symbols = "".join(re.escape(symbol) for symbol in data["unit_symbols"])
        return re.compile(rf"(?<=\d)\s*([{symbols}])")
