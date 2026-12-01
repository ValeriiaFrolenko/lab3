"""The whole way from the raw text to a bound problem, on the committed UDPipe markup of the bank.
The expected problems are the hand-written facts of problem_cases.json after binding. The bank was used
to write the extraction rules, so this is a regression test and says nothing about unseen problems."""
import itertools
import json
from dataclasses import fields, is_dataclass
from pathlib import Path

import pytest

from geosolver.analysis.udpipe.file_store import ConlluFileStore
from geosolver.analysis.udpipe.settings import UDPipeSettings
from geosolver.analysis.udpipe.source import ConlluSource
from geosolver.application.factory import ApplicationFactory
from geosolver.bank.reader import BankReader
from geosolver.binding.binder import Binder
from geosolver.errors import ExtractionError
from geosolver.model.elements import Magnitude
from geosolver.model.statements import Construction, EquationFact, GroupRatio, Relation, TriangleClass, ValueFact
from geosolver.ontology.ontology import Ontology
from tests.binding.problem_builder import ProblemBuilder

ROOT = Path(__file__).resolve().parents[2]
CASES = json.loads((ROOT / "tests/binding/problem_cases.json").read_text(encoding="utf-8"))
TASKS = {task.number: task.text for task in BankReader(ROOT / "bank/tasks.xlsx").read("bank")}


class SnapshotOnly(ConlluSource):
    """Fails instead of calling the service when the snapshot has no markup for a text."""

    identity = UDPipeSettings.load().model

    def conllu(self, text: str) -> str:
        stored = ConlluFileStore(ApplicationFactory.SNAPSHOT_DIR).read(self.identity, text)
        assert stored is not None, f"no snapshot for {text!r}"
        return stored


@pytest.fixture(scope="module")
def pipeline():
    return ApplicationFactory(conllu_source=SnapshotOnly()).create_pipeline("extraction")


class Canonical:
    """Writes a bound problem independently of the ids of its elements."""

    def __init__(self, problem, names: dict):
        self.problem, self.names = problem, names

    def form(self) -> tuple:
        elements = sorted((self.names[e.id], e.kind, e.name or "", e.role or "") for e in self.problem.elements)
        facts = sorted(self.text(fact) for fact in self.problem.facts)
        return elements, facts, self.text(self.problem.query)

    def text(self, node) -> str:
        if isinstance(node, str):
            return self.names.get(node, node)
        if isinstance(node, tuple):
            return "(" + ",".join(self.text(item) for item in node) + ")"
        if isinstance(node, (int, float)):
            return repr(float(node))  # the hand-written cases have integers, the extraction has floats
        if is_dataclass(node):
            values = [self.text(getattr(node, item.name)) for item in fields(node)]
            return type(node).__name__ + "[" + ";".join(values) + "]"
        return repr(node)


def same_problem(actual, expected) -> bool:
    """True when some one-to-one renaming of the ids makes the two problems equal."""
    if len(actual.elements) != len(expected.elements):
        return False
    group = lambda e: (e.kind, e.name or "", e.role or "")
    groups = sorted({group(e) for e in expected.elements})
    ours = [[e.id for e in actual.elements if group(e) == key] for key in groups]
    theirs = [[e.id for e in expected.elements if group(e) == key] for key in groups]
    if [len(item) for item in ours] != [len(item) for item in theirs]:
        return False
    target = Canonical(expected, {e.id: e.id for e in expected.elements}).form()
    for choice in itertools.product(*[itertools.permutations(item) for item in theirs]):
        names = {a: b for mine, other in zip(ours, choice) for a, b in zip(mine, other)}
        if Canonical(actual, names).form() == target:
            return True
    return False


@pytest.mark.parametrize("case", CASES, ids=[f"bank {case['task']}" for case in CASES])
def test_bank_text_gives_the_expected_problem(pipeline, case):
    actual = pipeline.run(TASKS[case["task"]]).problem
    expected = Binder(Ontology.load()).bind(ProblemBuilder.build(case))
    assert same_problem(actual, expected), f"\nactual:   {actual}\nexpected: {expected}"
