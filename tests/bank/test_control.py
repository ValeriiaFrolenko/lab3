"""Тести оцінювача банку й самого банку.

Перевіряють, що вердикти розрізняють відмову системи, хибну відповідь і збій коду, а також що
файл банку має очікуваний устрій: наскрізну нумерацію, відсутність повторів і те, що демо — це
справді частина банку.
"""

from pathlib import Path

import openpyxl
import pytest

from geosolver.bank.control import ControlEvaluator
from geosolver.bank.reader import BankReader, BankTask
from geosolver.errors import BankError, BindingError, ExtractionError, UDPipeError
from geosolver.model.answer import Answer
from tests.temporary import folder  # noqa: F401 — фікстура тимчасового каталогу

ROOT = Path(__file__).resolve().parents[2]
TASKS = BankReader(ROOT / "bank" / "tasks.xlsx").read()


class FakePipeline:
    """Відповідає тим, що їй дали: або `Answer`, або виняток, який треба підняти."""

    def __init__(self, outcome):
        self._outcome = outcome

    def run(self, text: str):
        if isinstance(self._outcome, Exception):
            raise self._outcome
        return type("State", (), {"answer": self._outcome})()


def verdict(outcome, task: BankTask) -> str:
    """Вердикт для задачи, коли конвеєр дав заданий результат."""
    return ControlEvaluator(FakePipeline(outcome), progress=lambda message: None).run([task])[0].verdict


SOLVABLE = BankTask(1, "text", 12.0, "cm")
UNSOLVABLE = BankTask(2, "text", None, None)


def answer(value: float, unit: str = "cm") -> Answer:
    return Answer("e", "length", value, unit)


def test_the_expected_number_and_unit_is_correct():
    assert verdict(answer(12.0), SOLVABLE) == "correct"


def test_a_number_inside_the_tolerance_is_correct():
    assert verdict(answer(12.009), SOLVABLE) == "correct"


def test_another_number_is_wrong():
    assert verdict(answer(12.02), SOLVABLE) == "wrong"


def test_another_unit_is_wrong():
    assert verdict(answer(12.0, "cm2"), SOLVABLE) == "wrong"


def test_a_refusal_of_a_solvable_task_is_refused_not_wrong():
    """Відмова — це нормальний результат, а не помилка: вона не має вважатися хибною відповіддю."""
    assert verdict(ExtractionError("not understood"), SOLVABLE) == "refused"
    assert verdict(BindingError("unknown element"), SOLVABLE) == "refused"


def test_a_refusal_of_a_task_that_must_be_refused_is_correct():
    assert verdict(ExtractionError("not enough data"), UNSOLVABLE) == "correct"


def test_a_number_for_a_task_that_must_be_refused_is_wrong():
    assert verdict(answer(5.0), UNSOLVABLE) == "wrong"


def test_a_failure_of_the_code_is_crashed_not_a_refusal():
    """Збій коду мусить бути видно окремо, інакше він загубиться серед відмов."""
    assert verdict(KeyError("x"), SOLVABLE) == "crashed"
    assert verdict(KeyError("x"), UNSOLVABLE) == "crashed"


def test_a_failure_of_the_service_is_crashed():
    assert verdict(UDPipeError("no connection"), SOLVABLE) == "crashed"


def test_counts_cover_every_verdict():
    evaluator = ControlEvaluator(FakePipeline(answer(12.0)), progress=lambda message: None)
    counts = ControlEvaluator.counts(evaluator.run([SOLVABLE, UNSOLVABLE]))
    assert counts == {"correct": 1, "refused": 0, "wrong": 1, "crashed": 0}


def test_the_bank_is_numbered_in_order():
    assert [task.number for task in TASKS] == list(range(1, len(TASKS) + 1))


def test_the_bank_has_no_sets():
    """Банк — один список задач, які система розв'язує; поділу на dev і holdout немає."""
    assert not hasattr(TASKS[0], "task_set")


def test_no_task_is_repeated():
    texts = [" ".join(task.text.lower().split()) for task in TASKS]
    assert len(texts) == len(set(texts))


def test_the_demo_bank_is_a_part_of_the_bank():
    by_number = {task.number: task for task in TASKS}
    demo = BankReader(ROOT / "bank" / "demo.xlsx").read()
    assert len(demo) >= 10
    assert all(by_number[task.number] == task for task in demo)


def test_a_file_without_the_columns_of_the_bank_is_rejected(folder):
    """Файл без потрібних заголовків мусить дати зрозумілу помилку, а не порожній список задач."""
    path = folder / "bad.xlsx"
    book = openpyxl.Workbook()
    book.active.append(["other"])
    book.save(path)
    with pytest.raises(BankError, match="no columns"):
        BankReader(path).read()
