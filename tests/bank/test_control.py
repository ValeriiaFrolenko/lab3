from pathlib import Path

import pytest

from geosolver.bank.control import ControlEvaluator, ControlReader, ControlTask
from geosolver.bank.reader import BankReader
from geosolver.errors import BindingError, ExtractionError, UDPipeError
from geosolver.model.answer import Answer

ROOT = Path(__file__).resolve().parents[2]
TASKS = ControlReader(ROOT / "control" / "control.xlsx").read()


class FakePipeline:
    """Answers with what it was given for the text of a task: an Answer or an exception to raise."""

    def __init__(self, outcome):
        self._outcome = outcome

    def run(self, text: str):
        if isinstance(self._outcome, Exception):
            raise self._outcome
        return type("State", (), {"answer": self._outcome})()


def verdict(outcome, task: ControlTask) -> str:
    return ControlEvaluator(FakePipeline(outcome), progress=lambda message: None).run([task])[0].verdict


SOLVABLE = ControlTask(1, "text", 12.0, "см")
UNSOLVABLE = ControlTask(2, "text", None, "см")


def answer(value: float, unit: str = "cm") -> Answer:
    return Answer("e", "length", value, unit)


def test_the_expected_number_and_unit_is_correct():
    assert verdict(answer(12.0), SOLVABLE) == "correct"


def test_a_number_inside_the_tolerance_is_correct():
    assert verdict(answer(12.0 + 1e-9), SOLVABLE) == "correct"


def test_another_number_is_wrong():
    assert verdict(answer(12.5), SOLVABLE) == "wrong"


def test_another_unit_is_wrong():
    assert verdict(answer(12.0, "cm2"), SOLVABLE) == "wrong"


def test_a_refusal_of_a_solvable_task_is_refused_not_wrong():
    assert verdict(ExtractionError("not understood"), SOLVABLE) == "refused"
    assert verdict(BindingError("unknown element"), SOLVABLE) == "refused"


def test_a_refusal_of_a_task_that_must_be_refused_is_correct():
    assert verdict(ExtractionError("not enough data"), UNSOLVABLE) == "correct"


def test_a_number_for_a_task_that_must_be_refused_is_wrong():
    assert verdict(answer(5.0), UNSOLVABLE) == "wrong"


def test_a_failure_of_the_code_is_crashed_not_a_refusal():
    assert verdict(KeyError("x"), SOLVABLE) == "crashed"
    assert verdict(KeyError("x"), UNSOLVABLE) == "crashed"


def test_a_failure_of_the_service_is_crashed():
    assert verdict(UDPipeError("no connection"), SOLVABLE) == "crashed"


def test_counts_cover_every_verdict():
    evaluator = ControlEvaluator(FakePipeline(answer(12.0)), progress=lambda message: None)
    counts = ControlEvaluator.counts(evaluator.run([SOLVABLE, UNSOLVABLE]))
    assert counts == {"correct": 1, "refused": 0, "wrong": 1, "crashed": 0}


def test_the_control_set_has_numbered_tasks_with_units():
    assert [task.number for task in TASKS] == list(range(1, len(TASKS) + 1))
    assert all(task.unit in ControlEvaluator.UNITS for task in TASKS)


def test_the_control_set_has_tasks_that_must_be_refused():
    assert sum(1 for task in TASKS if task.expected is None) == 2


def test_no_control_task_repeats_a_task_of_the_bank():
    bank = {task.text for task in BankReader(ROOT / "bank" / "bank.xlsx").read()}
    assert not bank & {task.text for task in TASKS}
