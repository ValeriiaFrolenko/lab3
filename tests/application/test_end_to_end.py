"""From the raw text of the bank to its numeric answer, on the committed UDPipe markup. The bank was used
to write the rules, so this is a regression test and says nothing about unseen problems."""
import pytest

from geosolver.application.factory import ApplicationFactory
from tests.application.test_extraction import TASKS, SnapshotOnly
from tests.solving.solver_cases import SolverCases

ANSWERS = SolverCases.bank_answers()


@pytest.fixture(scope="module")
def pipeline():
    return ApplicationFactory(conllu_source=SnapshotOnly()).create_pipeline("solve")


@pytest.mark.parametrize("number", sorted(TASKS))
def test_the_text_of_a_bank_task_gives_its_answer(pipeline, number):
    expected, unit = ANSWERS[number]
    answer = pipeline.run(TASKS[number]).answer
    assert answer.value == pytest.approx(expected, rel=1e-6)
    assert answer.unit == unit
