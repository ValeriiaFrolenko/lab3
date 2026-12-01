"""Крок конвеєра: морфологічна й синтаксична розмітка тексту.

Отримує текст після препроцесингу й формальних записів і кладе в стан його розмітку CoNLL-U.
"""

from geosolver.analysis.udpipe.source import ConlluSource
from geosolver.model.state import ProblemState
from geosolver.pipeline.step import PipelineStep


class ParseWithUDPipe(PipelineStep):
    """Морфологічна й синтаксична розмітка тексту."""

    name = "parse_udpipe"
    requires = frozenset({"text"})
    provides = frozenset({"conllu"})

    def __init__(self, source: ConlluSource):
        self._source = source

    def apply(self, state: ProblemState) -> ProblemState:
        return state.with_values(conllu=self._source.conllu(state.text))
