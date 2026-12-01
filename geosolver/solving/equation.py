import sympy
class Numbers:
    """Numeric tests for the values the equations give."""
    TOLERANCE = 1e-9
    TRANSCENDENTAL = (sympy.sin, sympy.cos, sympy.acos)
    @classmethod
    def positive(cls, value) -> bool:
        """True if the expression is a real number greater than zero."""
        number = cls.real(value)
        return number is not None and number > cls.TOLERANCE
    @classmethod
    def real(cls, value) -> float | None:
        try:
            number = complex(sympy.sympify(value).evalf())
        except (TypeError, ValueError):
            return None
        return number.real if abs(number.imag) <= cls.TOLERANCE and number == number else None
    @classmethod
    def tidy(cls, value):
        """Exact numbers stay exact; expressions with trigonometry become floats, so they stay short."""
        value = sympy.sympify(value)
        return value.evalf(15) if value.has(*cls.TRANSCENDENTAL) else value
    @classmethod
    def distinct(cls, values: list) -> list:
        result = []
        for value in values:
            if all(abs(cls.real(value) - cls.real(other)) > 1e-7 * (1 + abs(cls.real(other))) for other in result):
                result.append(value)
        return result
class Equation:
    """An expression that equals zero. `allowed` restricts the variables it may be solved for: the law of
    sines would give two angles for one sine, so it is only used to find sides."""
    SOLUTIONS = {}  # closed forms found so far, shared by all equations: the same formula recurs in every problem
    def __init__(self, expression: sympy.Expr, allowed: frozenset | None = None):
        self.expression = expression
        self.symbols = frozenset(expression.free_symbols)
        self.allowed = allowed
        self.polynomial = not expression.has(*Numbers.TRANSCENDENTAL)
        self._key = None
    def permits(self, symbol: sympy.Symbol) -> bool:
        return self.allowed is None or symbol in self.allowed
    def candidates(self, symbol: sympy.Symbol, known: dict) -> list | None:
        """The positive real values of the symbol, with the other variables taken from `known`.
        None if the equation cannot be solved for the symbol in closed form."""
        solutions = self._symbolic(symbol)
        if not solutions:
            return None
        values = [solution.xreplace(self._own(known)) for solution in solutions]
        return Numbers.distinct([Numbers.tidy(value) for value in values if Numbers.positive(value)])
    def key(self, mapping: dict | None = None) -> frozenset:
        """The equation up to the sign, with its variables renamed by the mapping: a = b and b = a are one."""
        if mapping is None and self._key is not None:
            return self._key
        expression = self.expression if mapping is None else self.expression.xreplace(mapping)
        key = frozenset({sympy.expand(expression), sympy.expand(-expression)})
        if mapping is None:
            self._key = key
        return key
    def residual(self, known: dict) -> float:
        """How far the equation is from holding when all its variables are known."""
        return abs(Numbers.real(self.substituted(known)) or 0.0)
    def substituted(self, known: dict) -> sympy.Expr:
        """The expression with the known variables replaced by their values."""
        return self.expression.xreplace(self._own(known))
    def _own(self, known: dict) -> dict:
        return {symbol: known[symbol] for symbol in self.symbols if symbol in known}
    def _symbolic(self, symbol: sympy.Symbol) -> list:
        key = (self.expression, symbol)
        if key not in self.SOLUTIONS:
            try:
                self.SOLUTIONS[key] = sympy.solve(self.expression, symbol)
            except NotImplementedError:
                self.SOLUTIONS[key] = []
        return self.SOLUTIONS[key]
