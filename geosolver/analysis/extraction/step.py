from geosolver.analysis.extraction.extractor import FactExtractor
from geosolver.model.state import ProblemState
from geosolver.pipeline.step import PipelineStep


class ExtractFacts(PipelineStep):
    """Builds the description of the problem: elements, facts and the query."""

    name = "extract_facts"
    requires = frozenset({"conllu", "entities", "equations"})
    provides = frozenset({"problem"})

    def __init__(self, extractor: FactExtractor):
        self._extractor = extractor

    def apply(self, state: ProblemState) -> ProblemState:
        problem = self._extractor.extract(state.conllu, state.entities, state.equations)
        return state.with_values(problem=problem)
