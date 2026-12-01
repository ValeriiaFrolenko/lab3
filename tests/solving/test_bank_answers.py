import pytest
from tests.solving.solver_cases import SolverCases
CASES = SolverCases.bank_cases()
ANSWERS = SolverCases.bank_answers()
@pytest.mark.parametrize("case", CASES, ids=lambda case: f"task {case['task']}")
def test_solver_gives_the_answer_of_the_bank(case):
    expected, unit = ANSWERS[case["task"]]
    answer = SolverCases.solve(case)
    assert answer.value == pytest.approx(expected, rel=1e-6)
    assert answer.unit == unit
def test_every_task_of_the_bank_has_facts():
    assert sorted(ANSWERS) == sorted(case["task"] for case in CASES)
