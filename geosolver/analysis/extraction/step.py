"""Крок конвеєра: побудова опису задачі.

Бере розмітку UDPipe, таблицю назв і формальні записи та створює `Problem` — елементи, факти
й те, що потрібно знайти.
"""

from geosolver.analysis.extraction.extractor import FactExtractor
from geosolver.model.state import ProblemState
from geosolver.pipeline.step import PipelineStep


class ExtractFacts(PipelineStep):
    """Будує опис задачі: елементи, факти та запит."""

    name = "extract_facts"
    requires = frozenset({"conllu", "entities", "equations"})
    provides = frozenset({"problem"})

    def __init__(self, extractor: FactExtractor):
        self._extractor = extractor

    def apply(self, state: ProblemState) -> ProblemState:
        problem = self._extractor.extract(state.conllu, state.entities, state.equations)
        return state.with_values(problem=problem)
