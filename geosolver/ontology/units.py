"""Одиниці виміру.

Кожна одиниця має вид (довжина, площа, градус) і множник до базової одиниці свого виду. Задача
розв'язується в базовій одиниці — це перша одиниця довжини, яка трапилася в умові, — а відповідь
переводиться назад у цю одиницю.
"""

from geosolver.errors import TaxonomyError


class Units:
    """Одиниці виміру: вид і множник до базової одиниці цього виду."""

    def __init__(self, data: dict):
        self._units = {name: (kind, float(factor)) for name, (kind, factor) in data["units"].items()}

    def kind(self, unit: str | None) -> str | None:
        """Вид одиниці: length, area чи angle; None для безрозмірної величини."""
        return None if unit is None else self._unit(unit)[0]

    def convert(self, value, unit: str | None, reference: str | None):
        """Значення, виражене в базовій одиниці довжини (площі — у її квадраті). Інші види лишаються
        без змін: градуси однакові в будь-якій задачі."""
        kind = self.kind(unit)
        if reference is None or kind not in ("length", "area"):
            return value
        base = self._unit(reference)[1]
        return value * self._unit(unit)[1] / (base if kind == "length" else base ** 2)

    def area_unit(self, length_unit: str | None) -> str | None:
        """Одиниця площі, що відповідає одиниці довжини (см → см²)."""
        return None if length_unit is None else f"{length_unit}2"

    def _unit(self, unit: str) -> tuple:
        if unit not in self._units:
            raise TaxonomyError(f"Unknown unit {unit!r}")
        return self._units[unit]
