"""Фабрика застосунку: єдине місце, яке знає всі конкретні класи.

Конвеєри описані даними в `pipeline/resources/pipelines.json`, а ця фабрика перетворює їх на
послідовність кроків. Завдяки цьому жоден крок не знає про інші, а весь склад системи змінюється
в одному файлі. Тут же вирішується, звідки брати розмітку UDPipe: із закоміченого снапшоту, з
кешу на диску або з самого сервісу.
"""

import json
from functools import cached_property
from pathlib import Path

from geosolver.analysis.extraction.builder import FactExtractorBuilder
from geosolver.analysis.extraction.step import ExtractFacts
from geosolver.analysis.formal.actions import RecordActions
from geosolver.analysis.formal.extractor import FormalExtractorBuilder
from geosolver.analysis.formal.language import RecordLanguage
from geosolver.analysis.formal.semantics import SemanticAnalyzer
from geosolver.analysis.formal.step import ExtractFormalRecords
from geosolver.analysis.formal.vocabulary import Vocabulary
from geosolver.analysis.udpipe.cached_source import CachedConlluSource
from geosolver.analysis.udpipe.rest_source import RestUDPipeSource
from geosolver.analysis.udpipe.settings import UDPipeSettings
from geosolver.analysis.udpipe.snapshot_source import SnapshotConlluSource
from geosolver.analysis.udpipe.source import ConlluSource
from geosolver.analysis.udpipe.step import ParseWithUDPipe
from geosolver.binding.binder import Binder
from geosolver.binding.step import BindElements
from geosolver.errors import PipelineError
from geosolver.ontology.ontology import Ontology
from geosolver.pipeline.pipeline import Pipeline
from geosolver.pipeline.step import PipelineStep
from geosolver.preprocessing import steps as preprocessing
from geosolver.preprocessing.rules import Rules
from geosolver.solving.solver import Solver
from geosolver.solving.step import SolveProblem


class ApplicationFactory:
    """Єдине місце, яке знає всі конкретні класи. Складає конвеєри за описом у `pipelines.json`;
    назва, що починається з `@`, означає інший конвеєр."""

    PIPELINES_FILE = Path(__file__).parents[1] / "pipeline" / "resources" / "pipelines.json"
    SNAPSHOT_DIR = Path(__file__).parents[2] / "data" / "udpipe_snapshot"

    def __init__(self, conllu_source: ConlluSource = None, cache_dir: str = "data/cache"):
        self._given_source = conllu_source
        self._cache_dir = cache_dir

    def create_pipeline(self, name: str) -> Pipeline:
        """Конвеєр за його назвою."""
        return Pipeline(self._step(step_name) for step_name in self._step_names(name))

    def create_snapshot_writer(self) -> ConlluSource:
        """Джерело, яке зберігає відповіді сервісу в закомічений снапшот."""
        return CachedConlluSource(RestUDPipeSource(UDPipeSettings.load()), self.SNAPSHOT_DIR)

    def create_extractor_builder(self) -> FormalExtractorBuilder:
        """Будівник вилучника формальних записів."""
        vocabulary = Vocabulary.load()
        return FormalExtractorBuilder(
            RecordLanguage.load(), vocabulary, RecordActions(vocabulary), SemanticAnalyzer(vocabulary))

    def create_fact_extractor_step(self) -> ExtractFacts:
        """Крок видобування фактів зі словником тієї самої мови."""
        vocabulary = Vocabulary.load()
        builder = FactExtractorBuilder(self._ontology.schema, vocabulary.units, vocabulary.reference_units)
        return ExtractFacts(builder.build())

    @cached_property
    def _ontology(self) -> Ontology:
        return Ontology.load()

    @cached_property
    def _definitions(self) -> dict:
        return json.loads(self.PIPELINES_FILE.read_text(encoding="utf-8"))

    @cached_property
    def _rules(self) -> Rules:
        return Rules.load()

    @cached_property
    def _source(self) -> ConlluSource:
        if self._given_source is not None:
            return self._given_source
        cached = CachedConlluSource(RestUDPipeSource(UDPipeSettings.load()), Path(self._cache_dir))
        return SnapshotConlluSource(cached, self.SNAPSHOT_DIR)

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
            "extract_formal_records": lambda: ExtractFormalRecords(self.create_extractor_builder()),
            "parse_udpipe": lambda: ParseWithUDPipe(self._source),
            "extract_facts": self.create_fact_extractor_step,
            "bind_elements": lambda: BindElements(Binder(self._ontology)),
            "solve_problem": lambda: SolveProblem(Solver(self._ontology)),
        }
        if name not in builders:
            raise PipelineError(f"Unknown step {name!r}")
        return builders[name]()
