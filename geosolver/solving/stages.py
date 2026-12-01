import itertools
from abc import ABC, abstractmethod
from geosolver.errors import SolvingError
from geosolver.ontology.ontology import Ontology
from geosolver.ontology.slots import Slots
from geosolver.solving.index import ProblemIndex
from geosolver.solving.layout import Layout
from geosolver.solving.names import NameResolver
class SearchStage(ABC):
    """One step of building the readings of a problem. It extends a reading in every possible way."""
    def __init__(self, problem, ontology: Ontology):
        self._problem = problem
        self._variables = ontology.variables
        self._index = ProblemIndex(problem)
    @abstractmethod
    def extend(self, layout: Layout):
        """Yields the layouts that continue the given one."""
    def _choose(self, layout: Layout, domains: dict):
        """Every way to give each element one of its candidates."""
        ids = list(domains)
        for combination in itertools.product(*(domains[item] for item in ids)):
            yield layout.with_slots(dict(zip(ids, combination)))
class LetterStage(SearchStage):
    """The letters of the name of a triangle can stand for its vertices in any order."""
    def extend(self, layout: Layout):
        names = {item.id: item.name for item in self._problem.elements if self._needs_letters(item)}
        for perms in itertools.product(Slots.permutations(), repeat=len(names)):
            result = layout
            for (triangle, name), perm in zip(names.items(), perms):
                result = result.with_letters(triangle, dict(zip(name, perm)))
            yield result
    def _needs_letters(self, element) -> bool:
        named = [item for item in self._problem.elements if item.triangle == element.id and item.name
                 and item.kind in ("side", "angle")]
        return element.kind == "triangle" and bool(element.name) and len(element.name) == 3 and bool(named)
class NamedStage(SearchStage):
    """Sides and angles that have a name are where their letters say."""
    def extend(self, layout: Layout):
        resolver = NameResolver()
        named = [item for item in self._problem.elements if item.kind in ("side", "angle") and item.name]
        for item in named:
            if not layout.vertices(item.triangle):
                raise SolvingError(f"{item.name!r} is named but the triangle {item.triangle!r} has no letters")
        for item in named:
            self._check_half(item, layout.vertices(item.triangle))
        yield layout.with_slots({item.id: resolver.token(item, layout.vertices(item.triangle)) for item in named})

    def _check_half(self, element, vertices: dict) -> None:
        """ABD with a point D that is not a vertex is half of the angle B only if BD is its bisector."""
        if element.kind != "angle" or not NameResolver.is_half(element, vertices):
            return
        vertex = element.name[1]
        outer = [letter for letter in (element.name[0], element.name[2]) if letter not in vertices]
        bisectors = [set(item.name or "") for item in self._index.of_kind("bisector")]
        if len(outer) != 1 or {vertex, outer[0]} not in bisectors:
            raise SolvingError(f"The angle {element.name!r} is not known to be cut off by a bisector")
class FreeStage(SearchStage):
    """Sides or angles that have no name can be anywhere their role allows."""
    ALPHABETS = {"side": Slots.SIDES, "angle": Slots.VERTICES}
    def __init__(self, problem, ontology: Ontology, kind: str):
        super().__init__(problem, ontology)
        self._kind = kind
    def extend(self, layout: Layout):
        free = [item for item in self._index.of_kind(self._kind) if layout.slot(item.id) is None]
        yield from self._choose(layout, {item.id: self._candidates(item) for item in free})
    def _candidates(self, element) -> tuple:
        allowed = self._variables.role_slots(element.role)
        return tuple(allowed) if allowed else tuple(self.ALPHABETS[self._kind])
class CevianStage(SearchStage):
    """A median, altitude or bisector whose side the text does not tell may be drawn to any side. If the
    readings give different values the problem is ambiguous; in an equilateral triangle they do not."""
    CEVIANS = ("altitude", "median", "bisector")
    LOCATING = ("drawn_to", "divides", "bisects")

    def extend(self, layout: Layout):
        free = [item for item in self._problem.elements if item.kind in self.CEVIANS and not self._located(item)]
        yield from self._choose(layout, {item.id: tuple(Slots.SIDES) for item in free})

    def _located(self, element) -> bool:
        return any(self._index.target(kind, element.id) is not None for kind in self.LOCATING)


class PartStage(SearchStage):
    """A part of a side is at one of the two ends of the side."""
    def extend(self, layout: Layout):
        aliases = self._index.alias_subjects()
        domains = {item.id: self._ends(item, layout) for item in self._index.of_kind("part") if item.id not in aliases}
        yield from self._choose(layout, domains)
    def _ends(self, part, layout: Layout) -> tuple:
        parent = self._index.target("part_of", part.id)
        side = layout.slot(parent) if parent else None
        if side is None:
            raise SolvingError(f"The part {part.id!r} is not part of a known side")
        return tuple(side + vertex for vertex in Slots.endpoints(side))
class ExtremumStage(SearchStage):
    """The smaller of two parts is the first or the second one; both are tried."""
    def extend(self, layout: Layout):
        relations = self._index.relations(*ProblemIndex.EXTREMA)
        positions = [index for index, _ in relations]
        for chosen in itertools.product(*(range(len(item.objects)) for _, item in relations)):
            yield layout.with_extrema(dict(zip(positions, chosen)))
