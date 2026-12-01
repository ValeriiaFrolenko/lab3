"""Словник мови умов: слова → поняття онтології.

`Lexicon` читає `resources/lexicon_uk.json` і перевіряє, що кожне слово посилається на поняття,
яке справді є в таксономії. У коді видобування немає жодного українського слова — усі вони тут.
"""

import json
from pathlib import Path

from geosolver.errors import TaxonomyError
from geosolver.ontology.schema import ElementSchema

DEFAULT_LEXICON_FILE = Path(__file__).parent / "resources" / "lexicon_uk.json"


class Lexicon:
    """Слова однієї природної мови, зіставлені з поняттями онтології. Усі рядки природної мови
    видобування беруться з файлу даних."""

    def __init__(self, data: dict, units: dict, schema: ElementSchema):
        self._data = data
        self.units = dict(units)
        self._check(schema)

    @classmethod
    def load(cls, units: dict, schema: ElementSchema, path: Path = DEFAULT_LEXICON_FILE) -> "Lexicon":
        """Читає словник із файлу даних."""
        return cls(json.loads(Path(path).read_text(encoding="utf-8")), units, schema)

    def __getitem__(self, section: str):
        """Розділ словника: elements, roles, selectors, value_verbs тощо."""
        return self._data[section]

    def has(self, section: str, lemma: str) -> bool:
        """Чи є слово в цьому розділі словника."""
        return lemma in self._data[section]

    def get(self, section: str, lemma: str):
        """Значення слова в розділі, або None, якщо його там немає."""
        return self._data[section].get(lemma)

    def unit_of(self, form: str) -> str | None:
        """Ідентифікатор одиниці за її написанням у тексті."""
        return self.units.get(form.lower())

    def _check(self, schema: ElementSchema) -> None:
        """Слово не повинне посилатися на поняття, якого онтологія не має."""
        for entry in self._data["elements"].values():
            if entry["kind"] is not None:
                schema.check_element(entry["kind"], entry.get("role"), None)
        for kinds in self._data["kind_modifiers"].values():
            for kind in kinds.values():
                schema.check_element(kind, None, None)
        for selector in self._data["selectors"].values():
            schema.selector_mode(selector)
        schema.check_element(self._data["part_noun_kind"], None, None)
        for role in self._data["angle_places"]["nouns"].values():
            schema.check_element("angle", role, None)
        if not self._data["elements"]:
            raise TaxonomyError("The lexicon has no element words")
