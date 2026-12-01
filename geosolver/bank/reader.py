import json
from dataclasses import dataclass
from pathlib import Path

import openpyxl

from geosolver.errors import BankError

DEFAULT_COLUMNS_FILE = Path(__file__).parent / "resources" / "columns.json"


@dataclass(frozen=True)
class BankTask:
    """A task of the bank. A task without an expected value must be refused by the system."""

    number: int
    text: str
    expected: float | None
    unit: str | None  # unit id: cm, cm2, deg
    task_set: str  # bank, dev, holdout


class BankReader:
    """Reads the problem bank: the first sheet, one task per row. The columns are found by their headers;
    the headers and the words used in the cells come from the data file."""

    def __init__(self, path: Path, columns_file: Path = DEFAULT_COLUMNS_FILE):
        self._path = Path(path)
        self._format = json.loads(Path(columns_file).read_text(encoding="utf-8"))

    def read(self, task_set: str | None = None) -> list:
        """The tasks of one set, or all of them."""
        sheet = openpyxl.load_workbook(self._path, read_only=True).worksheets[0]
        rows = sheet.iter_rows(values_only=True)
        columns = self._columns(next(rows))
        tasks = [self._task({key: row[index] for key, index in columns.items()}) for row in rows if any(row)]
        return [task for task in tasks if task_set in (None, task.task_set)]

    def _columns(self, header: tuple) -> dict:
        missing = [name for name in self._format["columns"].values() if name not in header]
        if missing:
            raise BankError(f"{self._path} has no columns {missing}")
        return {key: header.index(name) for key, name in self._format["columns"].items()}

    def _task(self, cells: dict) -> BankTask:
        number = int(cells["number"])
        refuse = cells["expected"] == self._format["expected"]["refuse"]
        if not refuse and cells["expected"] != self._format["expected"]["solve"]:
            raise BankError(f"Task {number}: unknown expectation {cells['expected']!r}")
        if refuse != (cells["value"] is None):
            raise BankError(f"Task {number}: a task has a value exactly when it must be solved")
        unit = None if refuse else self._unit(number, cells["unit"])
        value = None if refuse else float(cells["value"])
        return BankTask(number, str(cells["text"]), value, unit, str(cells["task_set"]))

    def _unit(self, number: int, symbol: str) -> str:
        if symbol not in self._format["units"]:
            raise BankError(f"Task {number}: unknown unit {symbol!r}")
        return self._format["units"][symbol]
