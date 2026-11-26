import json
from functools import cached_property
from pathlib import Path

from geosolver.analysis.formal.step import ExtractFormalRecords
from geosolver.analysis.udpipe.cached_source import CachedConlluSource
from geosolver.analysis.udpipe.rest_source import RestUDPipeSource
from geosolver.analysis.udpipe.source import ConlluSource
from geosolver.analysis.udpipe.step import ParseWithUDPipe
from geosolver.errors import PipelineError
from geosolver.pipeline.pipeline import Pipeline
from geosolver.pipeline.step import PipelineStep
from geosolver.preprocessing import steps as preprocessing
from geosolver.preprocessing.rules import Rules


class ApplicationFactory:
    """The only place that knows all concrete classes. Creates pipelines from their description in
    pipelines.json; a name that starts with @ stands for another pipeline."""

    PIPELINES_FILE = Path(__file__).parents[1] / "pipeline" / "resources" / "pipelines.json"

    def __init__(self, conllu_source: ConlluSource = None, cache_dir: str = "data/cache"):
        self._given_source = conllu_source
        self._cache_dir = cache_dir

    def create_pipeline(self, name: str) -> Pipeline:
        return Pipeline(self._step(step_name) for step_name in self._step_names(name))

    @cached_property
    def _definitions(self) -> dict:
        return json.loads(self.PIPELINES_FILE.read_text(encoding="utf-8"))

    @cached_property
    def _rules(self) -> Rules:
        return Rules.load()

    @cached_property
    def _source(self) -> ConlluSource:
        return self._given_source or CachedConlluSource(RestUDPipeSource(), Path(self._cache_dir))

    def _step_names(self, name: str) -> list:
        if name not in self._definitions:
            raise PipelineError(f"Unknown pipeline {name!r}")
        names = []
        for entry in self._definitions[name]:
            names += self._step_names(entry[1:]) if entry.startswith("@") else [entry]
        return names

    def _step(self, name: str) -> PipelineStep:
        builders = {
            "normalize_characters": lambda: preprocessing.NormalizeCharacters(self._rules),
            "remove_service_phrases": lambda: preprocessing.RemoveServicePhrases(self._rules),
            "replace_triangle_signs": lambda: preprocessing.ReplaceTriangleSigns(self._rules),
            "fix_homoglyphs": lambda: preprocessing.FixHomoglyphs(self._rules),
            "extract_entities": lambda: preprocessing.ExtractEntities(self._rules),
            "normalize_units": lambda: preprocessing.NormalizeUnits(self._rules),
            "fix_spacing": preprocessing.FixSpacing,
            "extract_formal_records": ExtractFormalRecords,
            "parse_udpipe": lambda: ParseWithUDPipe(self._source),
        }
        if name not in builders:
            raise PipelineError(f"Unknown step {name!r}")
        return builders[name]()
