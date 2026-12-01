"""Наскрізний тест: від сирого тексту банку до числової відповіді.

Розмітка UDPipe береться із закоміченого снапшоту, тож тест не ходить у мережу. Банк
використовувався під час написання правил, тому це регресивний тест: він показує, що нічого не
зламалося, і нічого не каже про задачі, яких система не бачила.

Задача, яку треба відхилити, перевіряється окремо: система мусить відмовити з поясненням, а не
дати число.
"""

from pathlib import Path

import pytest

from geosolver.application.factory import ApplicationFactory
from geosolver.bank.reader import BankReader
from geosolver.errors import GeosolverError
from tests.application.test_extraction import SnapshotOnly

ROOT = Path(__file__).resolve().parents[2]
BANK = BankReader(ROOT / "bank" / "tasks.xlsx").read()
SOLVABLE = [task for task in BANK if task.expected is not None]
UNSOLVABLE = [task for task in BANK if task.expected is None]
TOLERANCE = 0.01  # абсолютний: відповіді в банку округлені до трьох знаків


@pytest.fixture(scope="module")
def pipeline():
    return ApplicationFactory(conllu_source=SnapshotOnly()).create_pipeline("solve")


@pytest.mark.parametrize("task", SOLVABLE, ids=lambda task: f"task {task.number}")
def test_the_text_of_a_bank_task_gives_its_answer(pipeline, task):
    """Текст задачи дає саме той результат, який записано в банку."""
    answer = pipeline.run(task.text).answer
    assert answer.value == pytest.approx(task.expected, abs=TOLERANCE)
    assert answer.unit == task.unit


@pytest.mark.parametrize("task", UNSOLVABLE, ids=lambda task: f"task {task.number}")
def test_a_task_that_cannot_be_solved_is_refused(pipeline, task):
    """Задача без достатніх даних мусить відмовити з поясненням, а не дати будь-яке число."""
    with pytest.raises(GeosolverError) as error:
        pipeline.run(task.text)
    assert str(error.value)
