import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class EntityTable:
    """Names of points, segments and angles that were replaced in the text by placeholders.
    The table also owns the placeholder format, so later stages can recognise placeholders."""
    placeholder_format: str
    names: dict = field(default_factory=dict)  # placeholder -> original name

    def name_of(self, placeholder: str) -> str | None:
        return self.names.get(placeholder)

    @property
    def placeholder_pattern(self) -> str:
        prefix, _, suffix = self.placeholder_format.partition("{index}")
        return re.escape(prefix) + r"\d+" + re.escape(suffix)
