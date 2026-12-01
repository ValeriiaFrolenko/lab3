"""Увесь шлях від сирого тексту до зв'язаної задачі, на закоміченій розмітці UDPipe.

Очікувані задачі — це факти, написані вручну в `problem_cases.json`, після зв'язування. Банк
використовувався під час написання правил, тому це регресивний тест: він показує, що нічого не
зламалося, і нічого не каже про задачі, яких система не бачила.

Ідентифікатори елементів залежать від порядку згадування, тому задачі порівнюються з точністю до
взаємно однозначного перейменування: важливо, що будова та сама, а не що номери збіглися.
"""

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
from geosolver.ontology.ontology import Ontology
from tests.binding.problem_builder import ProblemBuilder

ROOT = Path(__file__).resolve().parents[2]
CASES = json.loads((ROOT / "tests" / "binding" / "problem_cases.json").read_text(encoding="utf-8"))
TASKS = {task.number: task.text for task in BankReader(ROOT / "bank" / "tasks.xlsx").read()}


class SnapshotOnly(ConlluSource):
    """Відмовляє замість звертання до сервісу, коли в снапшоті немає розмітки для тексту."""

    identity = UDPipeSettings.load().model

    def conllu(self, text: str) -> str:
        stored = ConlluFileStore(ApplicationFactory.SNAPSHOT_DIR).read(self.identity, text)
        assert stored is not None, f"no snapshot for {text!r}"
        return stored


@pytest.fixture(scope="module")
def pipeline():
    return ApplicationFactory(conllu_source=SnapshotOnly()).create_pipeline("extraction")


class Canonical:
    """Записує зв'язану задачу незалежно від ідентифікаторів її елементів."""

    def __init__(self, problem, names: dict):
        self.problem, self.names = problem, names

    def form(self) -> tuple:
        """Канонічний вигляд: елементи, факти й запит, відсортовані за змістом."""
        elements = sorted((self.names[e.id], e.kind, e.name or "", e.role or "") for e in self.problem.elements)
        facts = sorted(self.text(fact) for fact in self.problem.facts)
        return elements, facts, self.text(self.problem.query)

    def text(self, node) -> str:
        """Текстовий запис вузла, у якому ідентифікатори замінені назвами."""
        if isinstance(node, str):
            return self.names.get(node, node)
        if isinstance(node, tuple):
            return "(" + ",".join(self.text(item) for item in node) + ")"
        if isinstance(node, (int, float)):
            return repr(float(node))  # у ручних задачах цілі, у видобуванні — дробові
        if is_dataclass(node):
            values = [self.text(getattr(node, item.name)) for item in fields(node)]
            return type(node).__name__ + "[" + ";".join(values) + "]"
        return repr(node)


def same_problem(actual, expected) -> bool:
    """Чи існує взаємно однозначне перейменування ідентифікаторів, за якого задачі збігаються."""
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
