class InconsistentSystem(Exception):
    """The equations of the system contradict each other."""


class LinearSystem:
    """Gaussian elimination in floating point with a tolerance. The coefficients are sines and cosines of
    the known angles: exact elimination would have to build the algebraic field of all of them, which
    does not finish for angles such as 48 and 67 degrees. The tolerance keeps equations that depend on
    each other (the three forms of the law of sines) dependent in spite of rounding."""

    ZERO = 1e-9  # relative to the largest coefficient of a row, which is scaled to one
    RESIDUAL = 1e-6

    def __init__(self, rows: list, width: int):
        """rows: lists of `width` coefficients followed by the right-hand side."""
        self._rows = [self._scaled(row) for row in rows]
        self._width = width

    def determined(self) -> dict:
        """column index -> value, for the unknowns that have the same value in every solution."""
        pivots = self._reduce()
        self._check_consistency(len(pivots))
        result = {}
        for number, column in enumerate(pivots):
            others = (value for index, value in enumerate(self._rows[number][:-1]) if index != column)
            if all(abs(value) <= self.ZERO for value in others):
                result[column] = self._rows[number][-1]
        return result

    def _reduce(self) -> list:
        """Brings the rows to the reduced row echelon form; returns the pivot column of every leading row."""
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
        pivot = self._rows[top][column]
        self._rows[top] = [value / pivot for value in self._rows[top]]
        for index, row in enumerate(self._rows):
            if index != top:
                factor = row[column]
                self._rows[index] = [value - factor * lead for value, lead in zip(row, self._rows[top])]

    def _check_consistency(self, rank: int) -> None:
        """A row without unknowns must have a zero right-hand side."""
        scale = 1 + max((abs(row[-1]) for row in self._rows[:rank]), default=0)
        if any(abs(row[-1]) > self.RESIDUAL * scale for row in self._rows[rank:]):
            raise InconsistentSystem()

    @staticmethod
    def _scaled(row: list) -> list:
        largest = max(abs(value) for value in row[:-1])
        return [value / largest for value in row] if largest else list(row)
