from geosolver.analysis.udpipe.source import ConlluSource
from geosolver.model.state import ProblemState
from geosolver.pipeline.step import PipelineStep


class ParseWithUDPipe(PipelineStep):
    """Morphological and dependency markup of the text."""

    name = "parse_udpipe"
    requires = frozenset({"text"})
    provides = frozenset({"conllu"})

    def __init__(self, source: ConlluSource):
        self._source = source

    def apply(self, state: ProblemState) -> ProblemState:
        return state.with_values(conllu=self._source.conllu(state.text))
