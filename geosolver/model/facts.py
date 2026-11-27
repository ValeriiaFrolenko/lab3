from dataclasses import dataclass


@dataclass(frozen=True)
class Reference:
    """A measurable object named in the problem."""
    kind: str  # "angle", "segment", "perimeter" or "area"
    name: str


@dataclass(frozen=True)
class Quantity:
    value: float
    unit: str | None  # canonical unit id, for example "cm" or "deg"


@dataclass(frozen=True)
class Root:
    """Square root of a number."""
    radicand: float


@dataclass(frozen=True)
class Negated:
    operand: object


@dataclass(frozen=True)
class Sum:
    terms: tuple


@dataclass(frozen=True)
class Product:
    factors: tuple


@dataclass(frozen=True)
class Quotient:
    numerator: object
    denominator: object


@dataclass(frozen=True)
class Ratio:
    """a : b : c. An equation of two ratios states a proportion."""
    parts: tuple


@dataclass(frozen=True)
class Equation:
    """Expression = expression."""
    lhs: object
    rhs: object
