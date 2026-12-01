"""Тести розв'язувача на фактах, написаних руками.

Тут перевіряється сам розв'язувач — без видобування фактів із тексту. Це відокремлює помилки
математики від помилок розбору тексту: якщо задача з ручними фактами не розв'язується, проблема в
формулах, а не в мові.
"""

import pytest

from tests.solving.solver_cases import SolverCases

CASES = SolverCases.bank_cases()
ANSWERS = SolverCases.bank_answers()


@pytest.mark.parametrize("case", CASES, ids=lambda case: f"task {case['task']}")
def test_solver_gives_the_answer_of_the_bank(case):
    expected, unit = ANSWERS[case["task"]]
    answer = SolverCases.solve(case)
    assert answer.value == pytest.approx(expected, abs=0.01)
    assert answer.unit == unit


def test_every_case_is_a_task_of_the_bank():
    """Ручні факти описують задачи, які справді є в банку; зайвих номерів бути не може."""
    assert all(case["task"] in ANSWERS for case in CASES)
