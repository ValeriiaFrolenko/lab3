"""The demo bank and the whole problem bank on the committed UDPipe markup. The bank contains only tasks
the system solves, so this is a regression test: it says nothing about problems the system has not seen."""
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
    """Stands for the service in a run that may use only the committed markup."""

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
