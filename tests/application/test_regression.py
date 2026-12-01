"""The demo bank and the development set on the committed UDPipe markup. The development set was used to
improve the rules, so this is a regression test and says nothing about unseen problems."""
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
DEVELOPMENT = BankReader(ROOT / "bank" / "tasks.xlsx").read("dev")
NO_MARKUP = "UDPipe: no committed markup"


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


@pytest.mark.parametrize("task", DEVELOPMENT, ids=lambda task: f"task {task.number}")
def test_no_development_task_gets_a_wrong_answer(evaluator, task):
    result = evaluator.run([task])[0]
    if result.verdict == "crashed" and result.detail.startswith(NO_MARKUP):
        pytest.skip("no committed markup for this text")
    assert result.verdict in ("correct", "refused"), result.detail
