from geosolver.errors import PipelineError
from geosolver.model.state import ProblemState


class Pipeline:
    """Runs steps in the given order. The contract of every step is checked: all required fields must be
    provided by earlier steps (when the pipeline is created) and a step may change only fields it provides
    (when it runs)."""

    def __init__(self, steps):
        self._steps = tuple(steps)
        self._check_dependencies()

    @property
    def step_names(self) -> tuple:
        return tuple(step.name for step in self._steps)

    def run(self, raw_text: str) -> ProblemState:
        state = ProblemState.start(raw_text)
        for step in self._steps:
            state = self._apply(step, state)
        return state

    def _check_dependencies(self) -> None:
        available = set(ProblemState.INITIAL_FIELDS)
        for step in self._steps:
            unknown = step.provides - ProblemState.field_names()
            missing = step.requires - available
            if unknown or missing:
                raise PipelineError(
                    f"Step {step.name!r}: unknown fields {sorted(unknown)}, "
                    f"fields no earlier step provides {sorted(missing)}"
                )
            available |= step.provides

    @staticmethod
    def _apply(step, state: ProblemState) -> ProblemState:
        result = step.apply(state)
        undeclared = state.changed_fields(result) - step.provides
        if undeclared:
            raise PipelineError(f"Step {step.name!r} changed undeclared fields {sorted(undeclared)}")
        return result
