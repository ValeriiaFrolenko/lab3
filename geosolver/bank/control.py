from dataclasses import dataclass

from geosolver.bank.reader import BankTask
from geosolver.errors import GeosolverError, UDPipeError
from geosolver.model.answer import Answer
from geosolver.pipeline.pipeline import Pipeline


@dataclass(frozen=True)
class ControlResult:
    task: BankTask
    verdict: str  # one of ControlEvaluator.VERDICTS
    detail: str


class ControlEvaluator:
    """Runs tasks of the bank through a pipeline that ends with the solver and sorts every task into
    one of four verdicts.

    correct  - the expected number and unit, or a refusal of a task that must be refused;
    refused  - the system explained why it cannot solve a task that has an answer;
    wrong    - a number different from the expected one, or any number for a task that must be refused;
    crashed  - the code or the service failed: not a refusal, an error to fix."""

    VERDICTS = ("correct", "refused", "wrong", "crashed")
    TOLERANCE = 0.01  # absolute; the bank rounds irrational answers to three decimals

    def __init__(self, pipeline: Pipeline, progress=print):
        self._pipeline = pipeline
        self._progress = progress

    def run(self, tasks: list) -> list:
        results = []
        for task in tasks:
            results.append(self._judge(task))
            self._progress(f"{task.number}: {results[-1].verdict}")
        return results

    def _judge(self, task: BankTask) -> ControlResult:
        try:
            answer = self._pipeline.run(task.text).answer
        except UDPipeError as error:
            return ControlResult(task, "crashed", f"UDPipe: {error}")
        except GeosolverError as error:
            return ControlResult(task, "correct" if task.expected is None else "refused", str(error))
        except Exception as error:  # a failure of the code must be visible, not counted as a refusal
            return ControlResult(task, "crashed", f"{type(error).__name__}: {error}")
        return self._compare(task, answer)

    def _compare(self, task: BankTask, answer: Answer) -> ControlResult:
        shown = f"{answer.value} {answer.unit}"
        if task.expected is None:
            return ControlResult(task, "wrong", f"a number was given for a task that must be refused: {shown}")
        matches = abs(answer.value - task.expected) <= self.TOLERANCE and answer.unit == task.unit
        return ControlResult(task, "correct" if matches else "wrong", f"{shown}, expected {task.expected}")

    @classmethod
    def counts(cls, results: list) -> dict:
        return {verdict: sum(1 for result in results if result.verdict == verdict) for verdict in cls.VERDICTS}
