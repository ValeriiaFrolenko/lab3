"""Пошук усіх читань задачі.

`LayoutSearch` послідовно застосовує етапи розставлення елементів і відкидає читання, які не
проходять перевірок. Наприкінці лишає по одному представнику з кожної групи читань, що
відрізняються лише перейменуванням вершин, які теория не розрізняє: інакше та сама задача мала б
шість однакових розв'язків.
"""

from geosolver.model.elements import MAIN_TRIANGLE
from geosolver.ontology.ontology import Ontology
from geosolver.ontology.slots import Slots
from geosolver.solving.constraints import LayoutConstraints
from geosolver.solving.layout import Layout
from geosolver.solving.stages import CevianStage, ExtremumStage, FreeStage, LetterStage, NamedStage, PartStage
from geosolver.solving.theory import Theory


class LayoutSearch:
    """Знаходить усі читання задачі: де кожен елемент лежить у стандартному трикутнику."""

    def __init__(self, problem, ontology: Ontology, theory: Theory):
        self._problem = problem
        self._theory = theory
        self._constraints = LayoutConstraints(problem, ontology)
        self._stages = (
            LetterStage(problem, ontology), NamedStage(problem, ontology), FreeStage(problem, ontology, "side"),
            FreeStage(problem, ontology, "angle"), CevianStage(problem, ontology), PartStage(problem, ontology),
            ExtremumStage(problem, ontology),
        )

    def layouts(self) -> list:
        """Усі читання, які пройшли перевірки, по одному на групу еквівалентних."""
        partial = [Layout()]
        for stage in self._stages:
            partial = [more for layout in partial for more in stage.extend(layout) if self._constraints.holds(more)]
        return self._representatives(partial)

    def _representatives(self, layouts: list) -> list:
        """По одному читанню з кожної групи, що відрізняються лише назвами вершин. Представник
        береться серед побудованих: роль на зразок «основи» дозволяє лише частину місць, тож
        найменше перейменування не завжди є серед побудованих."""
        perms = self._perms()
        built = {item.key() for item in layouts}
        return [item for item in layouts
                if item.key() == min(key for key in (item.permuted(perm).key() for perm in perms) if key in built)]

    def _perms(self) -> tuple:
        """Перестановки, які не створюють нового читання. Для другого трикутника з власними
        сторонами чи кутами симетрія головного вже не діє."""
        others = [item for item in self._problem.elements if item.triangle != MAIN_TRIANGLE]
        if any(item.kind in ("side", "angle", "part") for item in others):
            return (Slots.identity(),)
        return self._theory.symmetries(MAIN_TRIANGLE)
