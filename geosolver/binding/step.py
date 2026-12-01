"""Крок конвеєра: зв'язування елементів.

Вирішує, що саме позначає кожне слово й кожна назва задачі, і приводить задачу до вигляду,
з яким може працювати розв'язувач.
"""

from geosolver.binding.binder import Binder
from geosolver.model.state import ProblemState
from geosolver.pipeline.step import PipelineStep


class BindElements(PipelineStep):
    """Вирішує, що позначає кожне слово й кожна назва задачі."""

    name = "bind_elements"
    requires = frozenset({"problem"})
    provides = frozenset({"problem"})

    def __init__(self, binder: Binder):
        self._binder = binder

    def apply(self, state: ProblemState) -> ProblemState:
        return state.with_values(problem=self._binder.bind(state.problem))
