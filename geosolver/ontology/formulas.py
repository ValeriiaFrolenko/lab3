"""Формули трикутників, подані як дані.

Кожен клас додає свої формули до формул предків. Формула із `symmetry: cyclic` записана один раз
для стандартного трикутника й автоматично розгортається на всі три його повороти — так теорема
синусів чи косинусів не дублюється вручну для кожної вершини.
"""

from dataclasses import dataclass

from geosolver.errors import TaxonomyError
from geosolver.ontology.hierarchy import ClassHierarchy
from geosolver.ontology.slots import Slots


@dataclass(frozen=True)
class Formula:
    """Рівняння, правдиве для кожного трикутника класу `concept`. `solve_for` перелічує змінні,
    відносно яких рівняння можна розв'язувати; без нього можна знайти будь-яку змінну."""

    concept: str
    equation: str
    solve_for: tuple | None = None


@dataclass(frozen=True)
class Implication:
    """Якщо записано перше рівняння, то друге теж справджується: рівні сторони лежать проти рівних кутів."""

    condition: str
    consequence: str


class FormulaBook:
    """Збірка формул усіх класів трикутників, прочитана з даних."""

    def __init__(self, data: dict, classes: ClassHierarchy):
        self._formulas = tuple(self._formula(item, classes, perm) for item in data["formulas"] for perm in self._perms(item))
        self._implications = tuple(
            Implication(Slots.rename_text(item["if"], perm), Slots.rename_text(item["then"], perm))
            for item in data["implications"] for perm in self._perms(item)
        )
        self._constructions = {kind: tuple(items) for kind, items in data["construction_equations"].items()}

    def for_concepts(self, concepts) -> tuple:
        """Усі формули, що стосуються заданого набору класів (з успадкуванням)."""
        return tuple(formula for formula in self._formulas if formula.concept in concepts)

    @property
    def implications(self) -> tuple:
        """Теореми, які додають рівняння до задачі."""
        return self._implications

    def construction(self, kind: str) -> tuple:
        """Рівняння, які пов'язують побудований трикутник із вихідним."""
        if kind not in self._constructions:
            raise TaxonomyError(f"No equations for the construction {kind!r}")
        return self._constructions[kind]

    @staticmethod
    def _perms(item: dict) -> tuple:
        """Набори перейменувань вершин для формули залежно від її симетрії."""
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
