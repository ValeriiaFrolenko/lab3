from dataclasses import dataclass
from geosolver.errors import TaxonomyError
from geosolver.ontology.hierarchy import ClassHierarchy
from geosolver.ontology.slots import Slots
@dataclass(frozen=True)
class Formula:
    """An equation that holds for every triangle of the class `concept`. `solve_for` lists the variables
    the equation may be solved for; without it any variable may be found from the others."""
    concept: str
    equation: str
    solve_for: tuple | None = None
@dataclass(frozen=True)
class Implication:
    """If the first equation is stated, the second one holds: equal sides lie opposite equal angles."""
    condition: str
    consequence: str
class FormulaBook:
    """The formulas of the triangle classes, as data. A class adds its own formulas to the ones of its
    ancestors. A formula with symmetry `cyclic` is written once and stands for its three rotations."""
    def __init__(self, data: dict, classes: ClassHierarchy):
        self._formulas = tuple(self._formula(item, classes, perm) for item in data["formulas"] for perm in self._perms(item))
        self._implications = tuple(
            Implication(Slots.rename_text(item["if"], perm), Slots.rename_text(item["then"], perm))
            for item in data["implications"] for perm in self._perms(item)
        )
        self._constructions = {kind: tuple(items) for kind, items in data["construction_equations"].items()}
    def for_concepts(self, concepts) -> tuple:
        return tuple(formula for formula in self._formulas if formula.concept in concepts)
    @property
    def implications(self) -> tuple:
        return self._implications
    def construction(self, kind: str) -> tuple:
        if kind not in self._constructions:
            raise TaxonomyError(f"No equations for the construction {kind!r}")
        return self._constructions[kind]
    @staticmethod
    def _perms(item: dict) -> tuple:
        symmetry = item.get("symmetry", "none")
        if symmetry not in ("none", "cyclic"):
            raise TaxonomyError(f"Unknown symmetry {symmetry!r}")
        return Slots.rotations() if symmetry == "cyclic" else (Slots.identity(),)
    @staticmethod
    def _formula(item: dict, classes: ClassHierarchy, perm: tuple) -> Formula:
        if not classes.knows(item["concept"]):
            raise TaxonomyError(f"A formula belongs to an unknown class {item['concept']!r}")
        solve_for = item.get("solve_for")
        names = None if solve_for is None else tuple(Slots.rename(name, perm) for name in solve_for)
        return Formula(item["concept"], Slots.rename_text(item["equation"], perm), names)
