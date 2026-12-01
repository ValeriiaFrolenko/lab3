from dataclasses import dataclass, field
from geosolver.ontology.slots import Slots
@dataclass(frozen=True, eq=False)
class Layout:
    """One reading of the problem: which vertex of the standard triangle each letter of the name is,
    which side or vertex each element is, and which of the compared elements is the extreme one.
    The formulas are written for the standard triangle; a layout puts the problem onto it."""
    letters: dict = field(default_factory=dict)  # triangle id -> {letter of the name: vertex}
    slots: dict = field(default_factory=dict)  # element id -> side, vertex or part of a side (cA)
    extrema: dict = field(default_factory=dict)  # position of a min_of/max_of fact -> index of the extreme object
    def slot(self, element_id: str) -> str | None:
        return self.slots.get(element_id)
    def vertices(self, triangle: str) -> dict:
        return self.letters.get(triangle, {})
    def with_letters(self, triangle: str, vertices: dict) -> "Layout":
        return Layout({**self.letters, triangle: vertices}, self.slots, self.extrema)
    def with_slots(self, slots: dict) -> "Layout":
        return Layout(self.letters, {**self.slots, **slots}, self.extrema)
    def with_extrema(self, extrema: dict) -> "Layout":
        return Layout(self.letters, self.slots, {**self.extrema, **extrema})
    def permuted(self, perm: tuple) -> "Layout":
        """The same reading after the vertices of the standard triangle are renamed."""
        letters = {tri: {letter: Slots.rename_token(vertex, perm) for letter, vertex in names.items()}
                   for tri, names in self.letters.items()}
        slots = {key: Slots.rename_token(token, perm) for key, token in self.slots.items()}
        return Layout(letters, slots, self.extrema)
    def key(self) -> tuple:
        letters = tuple(sorted((tri, tuple(sorted(names.items()))) for tri, names in self.letters.items()))
        return letters, tuple(sorted(self.slots.items())), tuple(sorted(self.extrema.items()))
