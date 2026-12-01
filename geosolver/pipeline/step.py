"""Один крок конвеєра.

Крок знає лише стан задачі й оголошує, які поля йому потрібні (`requires`) і які він може
змінити (`provides`). Він ніколи не звертається до іншого кроку — саме тому кроки можна
переставляти, додавати й замінювати, не чіпаючи решту.
"""

from abc import ABC, abstractmethod

from geosolver.model.state import ProblemState


class PipelineStep(ABC):
    """Один етап конвеєра. Крок знає лише стан задачі; про інші кроки він не знає нічого."""

    name: str = ""
    requires: frozenset = frozenset()
    provides: frozenset = frozenset()

    @abstractmethod
    def apply(self, state: ProblemState) -> ProblemState:
        """Повертає новий стан; переданий стан змінювати заборонено."""
