from geosolver.analysis.formal.extractor import FormalExtractorBuilder, FormalRecordExtractor
from geosolver.model.state import ProblemState
from geosolver.pipeline.step import PipelineStep


class ExtractFormalRecords(PipelineStep):
    """Takes formal records such as AB = BC out of the text and keeps them as equations."""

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
        if entity_pattern not in self._extractors:
            self._extractors[entity_pattern] = self._builder.build(entity_pattern)
        return self._extractors[entity_pattern]
