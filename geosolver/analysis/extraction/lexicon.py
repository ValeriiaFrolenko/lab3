import json
from pathlib import Path

from geosolver.errors import TaxonomyError
from geosolver.ontology.schema import ElementSchema

DEFAULT_LEXICON_FILE = Path(__file__).parent / "resources" / "lexicon_uk.json"


class Lexicon:
    """Words of one natural language mapped to concepts of the ontology. All natural-language strings
    of the extraction come from the data file."""

    def __init__(self, data: dict, units: dict, schema: ElementSchema):
        self._data = data
        self.units = dict(units)
        self._check(schema)

    @classmethod
    def load(cls, units: dict, schema: ElementSchema, path: Path = DEFAULT_LEXICON_FILE) -> "Lexicon":
        return cls(json.loads(Path(path).read_text(encoding="utf-8")), units, schema)

    def __getitem__(self, section: str):
        return self._data[section]

    def has(self, section: str, lemma: str) -> bool:
        return lemma in self._data[section]

    def get(self, section: str, lemma: str):
        return self._data[section].get(lemma)

    def unit_of(self, form: str) -> str | None:
        return self.units.get(form.lower())

    def _check(self, schema: ElementSchema) -> None:
        """A word must not point to a concept the ontology does not have."""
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
