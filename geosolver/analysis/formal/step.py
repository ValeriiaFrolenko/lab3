"""Крок конвеєра: вилучення формальних записів.

Витягує записи на зразок `AB = BC` із тексту задачі й зберігає їх як рівняння. У тексті замість
запису лишається маркер, тож решту речення зможе розібрати UDPipe.
"""

from geosolver.analysis.formal.extractor import FormalExtractorBuilder, FormalRecordExtractor
from geosolver.model.state import ProblemState
from geosolver.pipeline.step import PipelineStep


class ExtractFormalRecords(PipelineStep):
    """Витягує формальні записи з тексту й зберігає їх як рівняння."""

    name = "extract_formal_records"
    requires = frozenset({"text", "entities"})
    provides = frozenset({"text", "equations"})

    def __init__(self, builder: FormalExtractorBuilder):
        self._builder = builder
        self._extractors = {}

    def apply(self, state: ProblemState) -> ProblemState:
        extractor = self._extractor_for(state.entities.placeholder_pattern)
        result = extractor.extract(state.text, state.entities)
        return state.with_values(text=result.text, equations=result.equations)

    def _extractor_for(self, entity_pattern: str) -> FormalRecordExtractor:
        """Розбирач будується один раз на шаблон назв: шаблон стає частиною граматики."""
        if entity_pattern not in self._extractors:
            self._extractors[entity_pattern] = self._builder.build(entity_pattern)
        return self._extractors[entity_pattern]
