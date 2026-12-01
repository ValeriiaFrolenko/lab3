import sympy
from geosolver.errors import SolvingError
from geosolver.solving.equation import Equation, Numbers
class LayoutRejected(SolvingError):
    """The equations of one reading of the problem contradict each other."""
class LinearStep:
    """Finds the variables that a set of linear equations determines: from A + C = 70 and A + B + C = 180
    follows B = 110 although neither equation has one unknown."""
    def apply(self, equations: list, known: dict) -> bool:
        rows = [row for row in (self._row(item, known) for item in equations) if row is not None]
        unknown = sorted({symbol for row in rows for symbol in row.free_symbols}, key=lambda item: item.name)
        if not rows:
            return False
        solved = sympy.linsolve(rows, unknown)
        if not solved:
            raise LayoutRejected("The linear equations have no solution")
        return self._store(unknown, next(iter(solved)), known)
    @staticmethod
    def _row(equation: Equation, known: dict):
        expression = equation.substituted(known)
        unknown = list(expression.free_symbols)
        if not unknown:
            return None
        try:
            return expression if sympy.Poly(expression, *unknown).total_degree() <= 1 else None
        except sympy.PolynomialError:
            return None
    @staticmethod
    def _store(unknown: list, values: tuple, known: dict) -> bool:
        progress = False
        for symbol, value in zip(unknown, values):
            if value.free_symbols or symbol in known:
                continue
            if not Numbers.positive(value):
                raise LayoutRejected(f"{symbol} would not be positive")
            known[symbol] = Numbers.tidy(value)
            progress = True
        return progress
class JointStep:
    """Solves two polynomial equations with the same two unknowns together. The base of an isosceles
    triangle from the side and the altitude needs the area formula and Heron's formula at once."""
    def apply(self, equations: list, known: dict) -> bool:
        groups = {}
        for item in equations:
            unknown = item.symbols - known.keys()
            if len(unknown) == 2 and item.polynomial:
                groups.setdefault(frozenset(unknown), []).append(item)
        return any(self._solve(pair, group, known) for pair, group in groups.items() if len(group) >= 2)
    @staticmethod
    def _solve(pair: frozenset, group: list, known: dict) -> bool:
        unknown = sorted(pair, key=lambda item: item.name)
        solutions = sympy.solve([item.substituted(known) for item in group], unknown, dict=True)
        valid = [one for one in solutions if all(Numbers.positive(one.get(symbol)) for symbol in unknown)]
        if len(valid) != 1:
            return False
        known.update({symbol: Numbers.tidy(valid[0][symbol]) for symbol in unknown})
        return True
class Propagator:
    """Applies the equations until nothing new follows: an equation with one unknown gives its value, linear
    and paired equations give more. A contradiction rejects the whole reading of the problem."""
    TOLERANCE = 1e-6
    def __init__(self, equations: list):
        self._equations = equations
        self._steps = (LinearStep(), JointStep())
    def run(self, known: dict) -> dict:
        known = dict(known)
        while True:
            while self._sweep(known):
                pass
            if not any(step.apply(self._equations, known) for step in self._steps):
                return known
    def _sweep(self, known: dict) -> bool:
        progress = False
        for equation in self._equations:
            progress |= self._apply(equation, known)
        return progress
    def _apply(self, equation: Equation, known: dict) -> bool:
        unknown = equation.symbols - known.keys()
        if not unknown:
            self._verify(equation, known)
            return False
        if len(unknown) != 1:
            return False
        symbol = next(iter(unknown))
        values = equation.candidates(symbol, known) if equation.permits(symbol) else None
        if values is None:
            return False
        if not values:
            raise LayoutRejected(f"{symbol} has no positive value")
        if len(values) > 1:
            return False
        known[symbol] = values[0]
        return True
    def _verify(self, equation: Equation, known: dict) -> None:
        scale = 1 + max((abs(Numbers.real(value) or 0) for value in known.values()), default=0)
        if equation.residual(known) > self.TOLERANCE * scale:
            raise LayoutRejected(f"{equation.expression} = 0 does not hold")
