from geosolver.binding.binder import Binder
from geosolver.model.state import ProblemState
from geosolver.pipeline.step import PipelineStep


class BindElements(PipelineStep):
    """Decides which element every word and name of the problem stands for."""

    name = "bind_elements"
    requires = frozenset({"problem"})
    provides = frozenset({"problem"})

    def __init__(self, binder: Binder):
        self._binder = binder

    def apply(self, state: ProblemState) -> ProblemState:
        return state.with_values(problem=self._binder.bind(state.problem))
