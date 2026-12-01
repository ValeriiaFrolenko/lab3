from dataclasses import dataclass
from geosolver.errors import TaxonomyError
ANY = "*"
@dataclass(frozen=True)
class RelationSchema:
    """Which kinds of elements a relation links and how many objects it has."""
    subjects: frozenset
    objects: frozenset
    minimum: int
    maximum: int
    def accepts(self, subject_kind: str, object_kinds: tuple) -> bool:
        return (
            self._allows(self.subjects, subject_kind)
            and all(self._allows(self.objects, kind) for kind in object_kinds)
            and self.minimum <= len(object_kinds) <= self.maximum
        )
    @staticmethod
    def _allows(allowed: frozenset, kind: str) -> bool:
        return ANY in allowed or kind in allowed
class ElementSchema:
    """What the taxonomy says about elements: kinds with their measures, roles, selectors and relations."""
    def __init__(self, data: dict):
        self._kinds = data["kinds"]
        self._roles = data["roles"]
        self._unique_roles = {kind: frozenset(roles) for kind, roles in data["unique_roles"].items()}
        self._naming_roles = frozenset(data["naming_roles"])
        self._role_slots = data["role_slots"]
        self._selectors = data["selectors"]
        self._relations = {name: self._relation(item) for name, item in data["relations"].items()}
        self._constructions = data["constructions"]
        self._reference_measures = data["reference_measures"]
        self.generic_kind = data["generic_kind"]
        self.triangle_sides = data["triangle_sides"]
    @staticmethod
    def _relation(item: dict) -> RelationSchema:
        return RelationSchema(frozenset(item["subjects"]), frozenset(item["objects"]), item["min"], item["max"])
    def family(self, kind: str) -> str:
        return self._kind(kind)["family"]
    def measures(self, kind: str) -> tuple:
        return tuple(self._kind(kind)["measures"])
    def check_element(self, kind: str, role: str | None, selector: str | None) -> None:
        self._kind(kind)
        if role is not None and role not in self._roles.get(kind, {}):
            raise TaxonomyError(f"An element of kind {kind!r} cannot have the role {role!r}")
        if selector is not None:
            self.selector_mode(selector)
    def check_measure(self, kind: str, measure: str) -> None:
        if measure not in self.measures(kind):
            raise TaxonomyError(f"{measure!r} cannot be measured on an element of kind {kind!r}")
    def required_class(self, kind: str, role: str | None) -> str | None:
        return self._roles.get(kind, {}).get(role)
    def is_unique_role(self, kind: str, role: str | None) -> bool:
        return role in self._unique_roles.get(kind, frozenset())
    def capacity(self, kind: str, role: str | None) -> int | None:
        """How many elements of the kind and role a triangle has; None if it does not say."""
        if role is not None:
            return len(self._role_slots[role]) if role in self._role_slots else None
        return self.triangle_sides if kind in ("side", "angle") else None

    def is_naming_role(self, role: str | None) -> bool:

        return role in self._naming_roles
    def selector_mode(self, selector: str) -> str:
        if selector not in self._selectors:
            raise TaxonomyError(f"Unknown selector {selector!r}")
        return self._selectors[selector]
    def relation(self, kind: str) -> RelationSchema:
        if kind not in self._relations:
            raise TaxonomyError(f"Unknown relation {kind!r}")
        return self._relations[kind]
    def construction_source(self, kind: str) -> str:
        if kind not in self._constructions:
            raise TaxonomyError(f"Unknown construction {kind!r}")
        return self._constructions[kind]
    def reference_measure(self, reference_kind: str) -> str:
        if reference_kind not in self._reference_measures:
            raise TaxonomyError(f"A name of kind {reference_kind!r} has no measure")
        return self._reference_measures[reference_kind]
    def is_figure_measure(self, measure: str) -> bool:
        """Perimeter and area belong to the triangle itself, not to a named segment or angle."""
        return measure in self.measures("triangle")
    def _kind(self, kind: str) -> dict:
        if kind not in self._kinds:
            raise TaxonomyError(f"Unknown element kind {kind!r}")
        return self._kinds[kind]
