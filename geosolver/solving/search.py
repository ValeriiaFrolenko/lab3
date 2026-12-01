from geosolver.model.elements import MAIN_TRIANGLE
from geosolver.ontology.ontology import Ontology
from geosolver.ontology.slots import Slots
from geosolver.solving.constraints import LayoutConstraints
from geosolver.solving.layout import Layout
from geosolver.solving.stages import ExtremumStage, FreeStage, LetterStage, NamedStage, PartStage
from geosolver.solving.theory import Theory
class LayoutSearch:
    """Finds the readings of a problem: where every element lies in the standard triangle. Readings that
    differ only by renaming vertices that the theory cannot tell apart are one reading."""
    def __init__(self, problem, ontology: Ontology, theory: Theory):
        self._problem = problem
        self._theory = theory
        self._constraints = LayoutConstraints(problem, ontology)
        self._stages = (
            LetterStage(problem, ontology), NamedStage(problem, ontology), FreeStage(problem, ontology, "side"),
            FreeStage(problem, ontology, "angle"), PartStage(problem, ontology), ExtremumStage(problem, ontology),
        )
    def layouts(self) -> list:
        partial = [Layout()]
        for stage in self._stages:
            partial = [more for layout in partial for more in stage.extend(layout) if self._constraints.holds(more)]
        return self._representatives(partial)
    def _representatives(self, layouts: list) -> list:
        perms = self._perms()
        return [item for item in layouts if item.key() == min(item.permuted(perm).key() for perm in perms)]
    def _perms(self) -> tuple:
        others = [item for item in self._problem.elements if item.triangle != MAIN_TRIANGLE]
        if any(item.kind in ("side", "angle", "part") for item in others):
            return (Slots.identity(),)
        return self._theory.symmetries(MAIN_TRIANGLE)
