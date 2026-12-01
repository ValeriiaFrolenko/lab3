from geosolver.errors import TaxonomyError
class Units:
    """Units of measure: each has a kind (length, area, angle) and a factor to the base unit of that kind."""
    def __init__(self, data: dict):
        self._units = {name: (kind, float(factor)) for name, (kind, factor) in data["units"].items()}
    def kind(self, unit: str | None) -> str | None:
        return None if unit is None else self._unit(unit)[0]
    def convert(self, value, unit: str | None, reference: str | None):
        """The value in the reference unit of length (areas in its square); other units stay as they are."""
        kind = self.kind(unit)
        if reference is None or kind not in ("length", "area"):
            return value
        base = self._unit(reference)[1]
        return value * self._unit(unit)[1] / (base if kind == "length" else base ** 2)
    def area_unit(self, length_unit: str | None) -> str | None:
        return None if length_unit is None else f"{length_unit}2"
    def _unit(self, unit: str) -> tuple:
        if unit not in self._units:
            raise TaxonomyError(f"Unknown unit {unit!r}")
        return self._units[unit]
