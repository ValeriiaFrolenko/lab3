from abc import ABC, abstractmethod

from geosolver.model.state import ProblemState


class PipelineStep(ABC):
    """One stage of the pipeline. A step knows only the problem state and declares which of its fields
    it needs (requires) and which it may change (provides); it never refers to another step."""

    name: str = ""
    requires: frozenset = frozenset()
    provides: frozenset = frozenset()

    @abstractmethod
    def apply(self, state: ProblemState) -> ProblemState:
        """Returns the new state; the given one must not be modified."""
