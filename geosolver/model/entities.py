"""Таблиця назв, замінених плейсхолдерами.

Препроцесинг замінює назви точок, відрізків і кутів (`ABC`, `AB`, `∠B`) плейсхолдерами
`ENT1`, `ENT2`…, щоб UDPipe не сприймав великі літери як початок речення. Таблиця зберігає
відповідність «плейсхолдер → початкова назва», і саме з неї пізніші кроки відновлюють, що
означає `ENT3`.
"""

import re
from dataclasses import dataclass, field
from types import MappingProxyType


@dataclass(frozen=True)
class EntityTable:
    """Назви точок, відрізків і кутів, замінені в тексті плейсхолдерами."""

    placeholder_format: str  # шаблон плейсхолдера, наприклад "ENT{index}"
    names: dict = field(default_factory=dict)  # плейсхолдер -> початкова назва, лише читання

    def __post_init__(self):
        # незмінний словник, щоб пізніші кроки не могли переписати відповідність
        object.__setattr__(self, "names", MappingProxyType(dict(self.names)))

    def name_of(self, placeholder: str) -> str | None:
        """Початкова назва за плейсхолдером, або None, якщо такого плейсхолдера немає."""
        return self.names.get(placeholder)

    @property
    def placeholder_pattern(self) -> str:
        """Регулярний вираз, який розпізнає будь-який плейсхолдер цього формату."""
        prefix, _, suffix = self.placeholder_format.partition("{index}")
        return re.escape(prefix) + r"\d+" + re.escape(suffix)
