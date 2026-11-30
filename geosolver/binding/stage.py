from abc import ABC, abstractmethod
from geosolver.model.statements import Problem
class BindingStage(ABC):
    """One stage of binding. It returns a new problem; the given one is never modified."""
    @abstractmethod
    def apply(self, problem: Problem) -> Problem:
        """Returns the problem after this stage."""
