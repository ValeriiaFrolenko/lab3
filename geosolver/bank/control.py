from dataclasses import dataclass
from pathlib import Path

import openpyxl

from geosolver.errors import GeosolverError, UDPipeError
from geosolver.model.answer import Answer
from geosolver.pipeline.pipeline import Pipeline


@dataclass(frozen=True)
class ControlTask:
    """A task of the control set. A task without an expected value must be refused by the system."""

    number: int
    text: str
    expected: float | None
    unit: str | None


@dataclass(frozen=True)
class ControlResult:
    task: ControlTask
    verdict: str  # one of ControlEvaluator.VERDICTS
    detail: str


class ControlReader:
    """Reads the control set: the first sheet, one task per row; the columns are the number, the condition,
    the expected number (empty when the task must be refused) and the unit."""

    def __init__(self, path: Path):
        self._path = Path(path)

    def read(self) -> list:
        sheet = openpyxl.load_workbook(self._path, read_only=True).worksheets[0]
        rows = sheet.iter_rows(min_row=2, values_only=True)
        return [self._task(row) for row in rows if row[1]]

    @staticmethod
    def _task(row) -> ControlTask:
        expected = None if row[2] is None else float(row[2])
        return ControlTask(int(row[0]), str(row[1]), expected, row[3])


class ControlEvaluator:
    """Runs the tasks of the control set through a pipeline that ends with the solver and sorts every task into
    one of four verdicts. The control set was fixed before the first run and is not used to write rules.

    correct  - the expected number and unit, or a refusal of a task that must be refused;
    refused  - the system explained why it cannot solve a task that has an answer;
    wrong    - a number different from the expected one, or any number for a task that must be refused;
    crashed  - the code or the service failed: not a refusal, an error to fix."""

    VERDICTS = ("correct", "refused", "wrong", "crashed")
    UNITS = {"°": "deg", "см": "cm", "см²": "cm2"}
    TOLERANCE = 1e-6

    def __init__(self, pipeline: Pipeline, progress=print):
        self._pipeline = pipeline
        self._progress = progress

    def run(self, tasks: list) -> list:
        results = []
        for task in tasks:
            results.append(self._judge(task))
            self._progress(f"{task.number}: {results[-1].verdict}")
        return results

    def _judge(self, task: ControlTask) -> ControlResult:
        try:
            answer = self._pipeline.run(task.text).answer
        except UDPipeError as error:
            return ControlResult(task, "crashed", f"UDPipe: {error}")
        except GeosolverError as error:
            return ControlResult(task, "correct" if task.expected is None else "refused", str(error))
        except Exception as error:  # a failure of the code must be visible, not counted as a refusal
            return ControlResult(task, "crashed", f"{type(error).__name__}: {error}")
        return self._compare(task, answer)

    def _compare(self, task: ControlTask, answer: Answer) -> ControlResult:
        shown = f"{answer.value} {answer.unit}"
        if task.expected is None:
            return ControlResult(task, "wrong", f"a number was given for a task that must be refused: {shown}")
        matches = abs(answer.value - task.expected) <= self.TOLERANCE * abs(task.expected)
        matches = matches and answer.unit == self.UNITS[task.unit]
        return ControlResult(task, "correct" if matches else "wrong", f"{shown}, expected {task.expected}")

    @classmethod
    def counts(cls, results: list) -> dict:
        return {verdict: sum(1 for result in results if result.verdict == verdict) for verdict in cls.VERDICTS}
