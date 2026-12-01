from geosolver.model.state import ProblemState
from geosolver.pipeline.step import PipelineStep
from geosolver.solving.solver import Solver


class SolveProblem(PipelineStep):
    """Finds the value the query asks for."""

    name = "solve_problem"
    requires = frozenset({"problem"})
    provides = frozenset({"answer"})

    def __init__(self, solver: Solver):
        self._solver = solver

    def apply(self, state: ProblemState) -> ProblemState:
        return state.with_values(answer=self._solver.solve(state.problem))
