"""Читання банку задач.

Банк — це файл `*.xlsx`, де перший аркуш містить по одній задачі в рядку. Колонки шукаються за
заголовками, а не за номерами, тож порядок колонок можна змінювати. Задача, у якій немає числової
відповіді, мусить бути відхилена системою — це спосіб перевірити, що система не вигадує число.
"""

import json
from dataclasses import dataclass
from pathlib import Path

import openpyxl

from geosolver.errors import BankError

DEFAULT_COLUMNS_FILE = Path(__file__).parent / "resources" / "columns.json"


@dataclass(frozen=True)
class BankTask:
    """Задача банку. Задача без очікуваного значення мусить бути відхилена системою."""

    number: int
    text: str
    expected: float | None
    unit: str | None  # ідентифікатор одиниці: cm, cm2, deg


class BankReader:
    """Читає банк задач: перший аркуш, одна задача в рядку. Колонки визначаються за заголовками;
    заголовки й слова в клітинках беруться з файлу даних."""

    def __init__(self, path: Path, columns_file: Path = DEFAULT_COLUMNS_FILE):
        self._path = Path(path)
        self._format = json.loads(Path(columns_file).read_text(encoding="utf-8"))

    def read(self) -> list:
        """Усі задачі банку."""
        sheet = openpyxl.load_workbook(self._path, read_only=True).worksheets[0]
        rows = sheet.iter_rows(values_only=True)
        columns = self._columns(next(rows))
        return [self._task({key: row[index] for key, index in columns.items()}) for row in rows if any(row)]

    def _columns(self, header: tuple) -> dict:
        """Номери колонок за їхніми заголовками; відсутня колонка — помилка формату."""
        missing = [name for name in self._format["columns"].values() if name not in header]
        if missing:
            raise BankError(f"{self._path} has no columns {missing}")
        return {key: header.index(name) for key, name in self._format["columns"].items()}

    def _task(self, cells: dict) -> BankTask:
        """Задача з одного рядка, із перевіркою, що значення й очікування узгоджені."""
        number = int(cells["number"])
        refuse = cells["expected"] == self._format["expected"]["refuse"]
        if not refuse and cells["expected"] != self._format["expected"]["solve"]:
            raise BankError(f"Task {number}: unknown expectation {cells['expected']!r}")
        if refuse != (cells["value"] is None):
            raise BankError(f"Task {number}: a task has a value exactly when it must be solved")
        unit = None if refuse else self._unit(number, cells["unit"])
        value = None if refuse else float(cells["value"])
        return BankTask(number, str(cells["text"]), value, unit)

    def _unit(self, number: int, symbol: str) -> str:
        """Ідентифікатор одиниці за її написанням у банку."""
        if symbol not in self._format["units"]:
            raise BankError(f"Task {number}: unknown unit {symbol!r}")
        return self._format["units"][symbol]
