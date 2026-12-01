"""Рівняння та числові перевірки розв'язків.

`Equation` — вираз, що дорівнює нулю. `allowed` обмежує змінні, відносно яких рівняння можна
розв'язувати: теорема синусів дала б два кути для одного синуса, тож нею знаходять лише сторони.
`Numbers` перевіряє, чи є значення дійсним і додатним, і приводить результати до компактного
вигляду. `SOLUTIONS` кешує знайдені символьні розв'язки: та сама формула повторюється в кожній
задачі, тож рахувати її вдруге немає сенсу.
"""

import sympy


class Numbers:
    """Числові перевірки значень, які дають рівняння."""

    TOLERANCE = 1e-9
    TRANSCENDENTAL = (sympy.sin, sympy.cos, sympy.acos)

    @classmethod
    def positive(cls, value) -> bool:
        """Чи є вираз дійсним числом, більшим за нуль."""
        number = cls.real(value)
        return number is not None and number > cls.TOLERANCE

    @classmethod
    def real(cls, value) -> float | None:
        """Дійсне значення виразу, або None, якщо воно комплексне чи невизначене."""
        try:
            number = complex(sympy.sympify(value).evalf())
        except (TypeError, ValueError):
            return None
        return number.real if abs(number.imag) <= cls.TOLERANCE and number == number else None

    @classmethod
    def tidy(cls, value):
        """Точні числа лишаються точними; вирази з тригонометрією стають дробовими, щоб не розросталися."""
        value = sympy.sympify(value)
        return value.evalf(15) if value.has(*cls.TRANSCENDENTAL) else value

    @classmethod
    def distinct(cls, values: list) -> list:
        """Прибирає дублікати значень у межах допуску."""
        result = []
        for value in values:
            if all(abs(cls.real(value) - cls.real(other)) > 1e-7 * (1 + abs(cls.real(other))) for other in result):
                result.append(value)
        return result


class Equation:
    """Вираз, що дорівнює нулю."""

    SOLUTIONS = {}  # знайдені символьні розв'язки, спільні для всіх рівнянь

    def __init__(self, expression: sympy.Expr, allowed: frozenset | None = None):
        self.expression = expression
        self.symbols = frozenset(expression.free_symbols)
        self.allowed = allowed
        self.polynomial = not expression.has(*Numbers.TRANSCENDENTAL)
        self._key = None

    def permits(self, symbol: sympy.Symbol) -> bool:
        """Чи можна розв'язувати це рівняння відносно змінної."""
        return self.allowed is None or symbol in self.allowed

    def candidates(self, symbol: sympy.Symbol, known: dict) -> list | None:
        """Додатні дійсні значення змінної, коли інші змінні вже відомі. None, якщо рівняння не
        розв'язується символьно відносно цієї змінної."""
        solutions = self._symbolic(symbol)
        if not solutions:
            return None
        values = [solution.xreplace(self._own(known)) for solution in solutions]
        return Numbers.distinct([Numbers.tidy(value) for value in values if Numbers.positive(value)])

    def key(self, mapping: dict | None = None) -> frozenset:
        """Рівняння з точністю до знака, з перейменованими змінними: `a = b` і `b = a` — те саме."""
        if mapping is None and self._key is not None:
            return self._key
        expression = self.expression if mapping is None else self.expression.xreplace(mapping)
        key = frozenset({sympy.expand(expression), sympy.expand(-expression)})
        if mapping is None:
            self._key = key
        return key

    def residual(self, known: dict) -> float:
        """Наскільки рівняння далеке від виконання, коли всі змінні вже відомі."""
        return abs(Numbers.real(self.substituted(known)) or 0.0)

    def substituted(self, known: dict) -> sympy.Expr:
        """Вираз, у якому відомі змінні замінено їхніми значеннями."""
        return self.expression.xreplace(self._own(known))

    def _own(self, known: dict) -> dict:
        """Лише ті відомі значення, які стосуються цього рівняння."""
        return {symbol: known[symbol] for symbol in self.symbols if symbol in known}

    def _symbolic(self, symbol: sympy.Symbol) -> list:
        """Символьний розв'язок рівняння відносно змінної, з кешем."""
        key = (self.expression, symbol)
        if key not in self.SOLUTIONS:
            try:
                self.SOLUTIONS[key] = sympy.solve(self.expression, symbol)
            except NotImplementedError:
                self.SOLUTIONS[key] = []
        return self.SOLUTIONS[key]
