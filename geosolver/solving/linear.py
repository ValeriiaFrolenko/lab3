"""Розв'язання лінійних систем чисельним методом.

Коефіцієнти — синуси й косинуси відомих кутів. Точне виключення вимагало б побудувати алгебраїчне
поле всіх цих кутів, а це не завершується для кутів на зразок 48 і 67 градусів. Тому працюємо в
дробових числах із допуском: він же тримає залежними рівняння, що насправді залежні (три форми
теореми синусів), попри похибки округлення.
"""


class InconsistentSystem(Exception):
    """Рівняння системи суперечать одне одному."""


class LinearSystem:
    """Метод Гаусса в дробових числах із допуском."""

    ZERO = 1e-9  # відносно найбільшого коефіцієнта рядка, приведеного до одиниці
    RESIDUAL = 1e-6

    def __init__(self, rows: list, width: int):
        """rows: рядки по `width` коефіцієнтів, за ними права частина."""
        self._rows = [self._scaled(row) for row in rows]
        self._width = width

    def determined(self) -> dict:
        """Номер стовпця -> значення, для тих невідомих, які мають те саме значення в кожному розв'язку."""
        pivots = self._reduce()
        self._check_consistency(len(pivots))
        result = {}
        for number, column in enumerate(pivots):
            others = (value for index, value in enumerate(self._rows[number][:-1]) if index != column)
            if all(abs(value) <= self.ZERO for value in others):
                result[column] = self._rows[number][-1]
        return result

    def _reduce(self) -> list:
        """Приводить рядки до зведеної східчастої форми; повертає провідні стовпці."""
        pivots = []
        for column in range(self._width):
            top = len(pivots)
            if top == len(self._rows):
                break
            best = max(range(top, len(self._rows)), key=lambda index: abs(self._rows[index][column]))
            if abs(self._rows[best][column]) <= self.ZERO:
                continue
            self._rows[top], self._rows[best] = self._rows[best], self._rows[top]
            self._eliminate(top, column)
            pivots.append(column)
        return pivots

    def _eliminate(self, top: int, column: int) -> None:
        """Обнуляє цей стовпець у всіх рядках, крім провідного."""
        pivot = self._rows[top][column]
        self._rows[top] = [value / pivot for value in self._rows[top]]
        for index, row in enumerate(self._rows):
            if index != top:
                factor = row[column]
                self._rows[index] = [value - factor * lead for value, lead in zip(row, self._rows[top])]

    def _check_consistency(self, rank: int) -> None:
        """Рядок без невідомих мусить мати нульову праву частину."""
        scale = 1 + max((abs(row[-1]) for row in self._rows[:rank]), default=0)
        if any(abs(row[-1]) > self.RESIDUAL * scale for row in self._rows[rank:]):
            raise InconsistentSystem()

    @staticmethod
    def _scaled(row: list) -> list:
        """Ділить рядок на найбільший коефіцієнт, щоб допуск був відносним."""
        largest = max(abs(value) for value in row[:-1])
        return [value / largest for value in row] if largest else list(row)
