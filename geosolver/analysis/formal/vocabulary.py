import json
import re
from dataclasses import dataclass
from pathlib import Path

DEFAULT_VOCABULARY_FILE = Path(__file__).parent / "resources" / "vocabulary_uk.json"


@dataclass(frozen=True)
class Vocabulary:
    angle_symbol: str
    units: dict  # surface form -> canonical unit id
    angle_name_lengths: frozenset  # allowed numbers of points
    segment_name_lengths: frozenset
    symbols: dict  # reserved one-letter name -> kind of quantity
    record_marker_format: str
    reference_units: dict  # kind of a name -> unit ids it can be measured in

    @classmethod
    def load(cls, path: Path = DEFAULT_VOCABULARY_FILE) -> "Vocabulary":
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
        """Values for the {name} placeholders used in the lexical table and in the grammar."""
        units = "|".join(re.escape(unit) for unit in sorted(self.units, key=len, reverse=True))
        return {"entity": entity_pattern, "units": units}
