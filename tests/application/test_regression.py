"""Демо-банк і весь банк задач на закоміченій розмітці UDPipe.

Банк містить лише те, що система розв'язує (або правильно відхиляє), тому це регресивний тест:
він показує, що нічого не зламалося, і нічого не каже про задачі, яких система не бачила.

Жоден збій коду не зараховується: він завжди означає дефект, на відміну від відмови.
"""

from pathlib import Path

import pytest

from geosolver.analysis.udpipe.settings import UDPipeSettings
from geosolver.analysis.udpipe.snapshot_source import SnapshotConlluSource
from geosolver.analysis.udpipe.source import ConlluSource
from geosolver.application.factory import ApplicationFactory
from geosolver.bank.control import ControlEvaluator
from geosolver.bank.reader import BankReader
from geosolver.errors import UDPipeError

ROOT = Path(__file__).resolve().parents[2]
DEMO = BankReader(ROOT / "bank" / "demo.xlsx").read()
BANK = BankReader(ROOT / "bank" / "tasks.xlsx").read()


class NoService(ConlluSource):
    """Замінює сервіс у прогоні, якому дозволено користуватися лише закоміченою розміткою."""

    identity = UDPipeSettings.load().model

    def conllu(self, text: str) -> str:
        raise UDPipeError("no committed markup")


@pytest.fixture(scope="module")
def evaluator():
    pipeline = ApplicationFactory(conllu_source=SnapshotConlluSource(NoService(), ApplicationFactory.SNAPSHOT_DIR)).create_pipeline("solve")
    return ControlEvaluator(pipeline, progress=lambda message: None)


@pytest.mark.parametrize("task", DEMO, ids=lambda task: f"task {task.number}")
def test_every_demo_task_is_solved(evaluator, task):
    result = evaluator.run([task])[0]
    assert result.verdict == "correct", result.detail


@pytest.mark.parametrize("task", BANK, ids=lambda task: f"task {task.number}")
def test_every_bank_task_is_solved(evaluator, task):
    result = evaluator.run([task])[0]
    assert result.verdict == "correct", result.detail


def test_no_task_of_the_bank_crashes(evaluator):
    """У банку не має бути ні збоїв, ні хибних відповідей: обидва означають дефект."""
    counts = ControlEvaluator.counts(evaluator.run(BANK))
    assert counts["crashed"] == 0
    assert counts["wrong"] == 0
