from geosolver.errors import TaxonomyError
class VariableSchema:
    """How the measures of elements are named in the formulas: the length of the median drawn to the side c
    is m_c, the exterior angle at A is ext_A. The templates and the slots of roles come from the taxonomy."""
    def __init__(self, data: dict):
        self._templates = data["variables"]
        self._variants = data["angle_variants"]
        self._role_slots = {role: tuple(slots) for role, slots in data["role_slots"].items()}
    def template(self, kind: str, measure: str) -> str:
        try:
            return self._templates[kind][measure]
        except KeyError:
            raise TaxonomyError(f"No variable for the {measure!r} of an element of kind {kind!r}") from None
    def variant(self, name: str) -> str:
        if name not in self._variants:
            raise TaxonomyError(f"Unknown variant of an angle {name!r}")
        return self._variants[name]
    def role_slots(self, role: str | None) -> tuple | None:
        """Which sides of a triangle in canonical position can have the role; None if the role fixes nothing."""
        return self._role_slots.get(role)
