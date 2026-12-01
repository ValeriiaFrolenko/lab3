"""Оцінювання прогону банку.

`ControlEvaluator` проганяє задачи через конвеєр і розкладає кожну на один із чотирьох вердиктів.
Розрізнення принципове: відмова — це нормальна робота системи, збій коду чи сервісу — ні.
Хибною вважається лише відповідь, яка не збігається з очікуваною, або число там, де система
мусила відмовити.
"""

from dataclasses import dataclass

from geosolver.bank.reader import BankTask
from geosolver.errors import GeosolverError, UDPipeError
from geosolver.model.answer import Answer
from geosolver.pipeline.pipeline import Pipeline


@dataclass(frozen=True)
class ControlResult:
    """Результат однієї задачи: вердикт і пояснення."""

    task: BankTask
    verdict: str  # один із ControlEvaluator.VERDICTS
    detail: str


class ControlEvaluator:
    """Проганяє задачи банку й сортує кожну в один із чотирьох вердиктів.

    correct — очікуване число й одиниця, або відмова там, де задачу треба відхилити;
    refused — система пояснила, чому не може розв'язати задачу, у якої є відповідь;
    wrong — інше число, або будь-яке число для задачи, яку треба відхилити;
    crashed — збій коду або сервісу: не відмова, а помилка, яку треба виправити."""

    VERDICTS = ("correct", "refused", "wrong", "crashed")
    TOLERANCE = 0.01  # абсолютний; ірраціональні відповіді в банку округлені до трьох знаків

    def __init__(self, pipeline: Pipeline, progress=print):
        self._pipeline = pipeline
        self._progress = progress

    def run(self, tasks: list) -> list:
        """Результати для всіх задач у заданому порядку."""
        results = []
        for task in tasks:
            results.append(self._judge(task))
            self._progress(f"{task.number}: {results[-1].verdict}")
        return results

    def _judge(self, task: BankTask) -> ControlResult:
        """Розв'язує задачу й визначає вердикт."""
        try:
            answer = self._pipeline.run(task.text).answer
        except UDPipeError as error:
            return ControlResult(task, "crashed", f"UDPipe: {error}")
        except GeosolverError as error:
            return ControlResult(task, "correct" if task.expected is None else "refused", str(error))
        except Exception as error:  # збій коду мусить бути видно, а не вважатися відмовою
            return ControlResult(task, "crashed", f"{type(error).__name__}: {error}")
        return self._compare(task, answer)

    def _compare(self, task: BankTask, answer: Answer) -> ControlResult:
        """Порівнює відповідь з очікуваною."""
        shown = f"{answer.value} {answer.unit}"
        if task.expected is None:
            return ControlResult(task, "wrong", f"a number was given for a task that must be refused: {shown}")
        matches = abs(answer.value - task.expected) <= self.TOLERANCE and answer.unit == task.unit
        return ControlResult(task, "correct" if matches else "wrong", f"{shown}, expected {task.expected}")

    @classmethod
    def counts(cls, results: list) -> dict:
        """Скільки задач отримали кожен вердикт."""
        return {verdict: sum(1 for result in results if result.verdict == verdict) for verdict in cls.VERDICTS}
