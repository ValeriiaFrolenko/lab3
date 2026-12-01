"""Одне читання задачі.

Читання (layout) каже, якою вершиною стандартного трикутника є кожна літера назви, якою стороною
або вершиною є кожен елемент і який із порівнюваних елементів уважати крайнім. Формули написані
один раз для стандартного трикутника, а читання накладає на нього конкретну задачу.
"""

from dataclasses import dataclass, field

from geosolver.ontology.slots import Slots


@dataclass(frozen=True, eq=False)
class Layout:
    """Одне читання задачі: де в стандартному трикутнику лежить кожен елемент."""

    letters: dict = field(default_factory=dict)  # ідентифікатор трикутника -> {літера назви: вершина}
    slots: dict = field(default_factory=dict)  # ідентифікатор елемента -> сторона, вершина чи частина сторони
    extrema: dict = field(default_factory=dict)  # позиція факту min_of/max_of -> номер крайнього об'єкта

    def slot(self, element_id: str) -> str | None:
        """Де стоїть елемент у цьому читанні."""
        return self.slots.get(element_id)

    def vertices(self, triangle: str) -> dict:
        """Якій вершині відповідає кожна літера назви трикутника."""
        return self.letters.get(triangle, {})

    def with_letters(self, triangle: str, vertices: dict) -> "Layout":
        """Те саме читання з іншим зіставленням літер і вершин."""
        return Layout({**self.letters, triangle: vertices}, self.slots, self.extrema)

    def with_slots(self, slots: dict) -> "Layout":
        """Те саме читання з дописаними позиціями елементів."""
        return Layout(self.letters, {**self.slots, **slots}, self.extrema)

    def with_extrema(self, extrema: dict) -> "Layout":
        """Те саме читання з вибраними крайніми елементами."""
        return Layout(self.letters, self.slots, {**self.extrema, **extrema})

    def permuted(self, perm: tuple) -> "Layout":
        """Те саме читання після перейменування вершин стандартного трикутника."""
        letters = {tri: {letter: Slots.rename_token(vertex, perm) for letter, vertex in names.items()}
                   for tri, names in self.letters.items()}
        slots = {key: Slots.rename_token(token, perm) for key, token in self.slots.items()}
        return Layout(letters, slots, self.extrema)

    def key(self) -> tuple:
        """Сталий ключ читання — для пошуку однакових і групування."""
        letters = tuple(sorted((tri, tuple(sorted(names.items()))) for tri, names in self.letters.items()))
        return letters, tuple(sorted(self.slots.items())), tuple(sorted(self.extrema.items()))
