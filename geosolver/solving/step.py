"""Крок конвеєра: розв'язання задачі.

Знаходить значення, яке просить запит зв'язаної задачі, і кладе його в поле `answer`.
"""

from geosolver.model.state import ProblemState
from geosolver.pipeline.step import PipelineStep
from geosolver.solving.solver import Solver


class SolveProblem(PipelineStep):
    """Знаходить значення, яке просить запит."""

    name = "solve_problem"
    requires = frozenset({"problem"})
    provides = frozenset({"answer"})

    def __init__(self, solver: Solver):
        self._solver = solver

    def apply(self, state: ProblemState) -> ProblemState:
        return state.with_values(answer=self._solver.solve(state.problem))
