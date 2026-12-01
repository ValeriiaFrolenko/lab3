"""Словник формальних записів: одиниці, допустимі довжини назв, зарезервовані символи.

`Vocabulary` читає `resources/vocabulary_uk.json`. Зарезервовані символи (`P` — периметр,
`S` — площа) дозволяють писати записи на зразок `S = 24 см²` і `P = 30 см`.
"""

import json
import re
from dataclasses import dataclass
from pathlib import Path

DEFAULT_VOCABULARY_FILE = Path(__file__).parent / "resources" / "vocabulary_uk.json"


@dataclass(frozen=True)
class Vocabulary:
    """Дані, потрібні, щоб прочитати й перевірити формальні записи."""

    angle_symbol: str
    units: dict  # написання одиниці -> канонічний ідентифікатор
    angle_name_lengths: frozenset  # допустима кількість точок у назві кута
    segment_name_lengths: frozenset
    symbols: dict  # зарезервована однолітерна назва -> вид величини
    record_marker_format: str
    reference_units: dict  # вид назви -> одиниці, у яких її можна міряти

    @classmethod
    def load(cls, path: Path = DEFAULT_VOCABULARY_FILE) -> "Vocabulary":
        """Читає словник із файлу даних."""
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(
            angle_symbol=data["angle_symbol"],
            units=data["units"],
            angle_name_lengths=frozenset(data["angle_name_lengths"]),
            segment_name_lengths=frozenset(data["segment_name_lengths"]),
            symbols=data["symbols"],
            record_marker_format=data["record_marker_format"],
            reference_units=data["reference_units"],
        )

    def substitutions(self, entity_pattern: str) -> dict:
        """Значення для шаблонів `{name}`, які використовуються в лексичній таблиці й граматиці."""
        units = "|".join(re.escape(unit) for unit in sorted(self.units, key=len, reverse=True))
        return {"entity": entity_pattern, "units": units}
