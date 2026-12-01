"""Складові задачі: числа й вирази, з яких будуються факти та рівняння.

Ці класи описують «сирі» дані умови — те, що ще не прив'язане до елементів. `Reference`
називає об'єкт так, як його написав текст (`AB`, `∠B`), і лише зв'язувач перетворює її на
`Magnitude`. Решта класів — арифметика над цими величинами, яку будує розбирач записів.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Reference:
    """Окремо названий у тексті об'єкт, який можна виміряти."""

    kind: str  # "angle", "segment", "perimeter" або "area"
    name: str  # AB, B, ABC


@dataclass(frozen=True)
class Quantity:
    """Число з одиницею; одиниця — канонічний ідентифікатор (cm, deg, cm2)."""

    value: float
    unit: str | None


@dataclass(frozen=True)
class Root:
    """Квадратний корінь із числа."""

    radicand: float


@dataclass(frozen=True)
class Negated:
    """Вирази зі знаком мінус."""

    operand: object


@dataclass(frozen=True)
class Sum:
    """Сума доданків."""

    terms: tuple


@dataclass(frozen=True)
class Product:
    """Добуток множників."""

    factors: tuple


@dataclass(frozen=True)
class Quotient:
    """Частка від ділення."""

    numerator: object
    denominator: object


@dataclass(frozen=True)
class Ratio:
    """Відношення a : b : c. Рівність двох відношень задає пропорцію."""

    parts: tuple


@dataclass(frozen=True)
class Equation:
    """Рівність «ліва частина = права частина»."""

    lhs: object
    rhs: object
