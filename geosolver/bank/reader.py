from dataclasses import dataclass
from pathlib import Path

import openpyxl


@dataclass(frozen=True)
class BankTask:
    number: int
    text: str


class BankReader:
    """Reads the problem bank: the first sheet, one task per row, the number in the first column
    and the condition in the second."""

    NUMBER_COLUMN = 0
    CONDITION_COLUMN = 1

    def __init__(self, path: Path):
        self._path = Path(path)

    def read(self) -> list:
        sheet = openpyxl.load_workbook(self._path, read_only=True).worksheets[0]
        rows = sheet.iter_rows(min_row=2, values_only=True)
        return [
            BankTask(int(row[self.NUMBER_COLUMN]), str(row[self.CONDITION_COLUMN]))
            for row in rows
            if row[self.CONDITION_COLUMN]
        ]
