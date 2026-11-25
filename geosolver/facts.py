from dataclasses import dataclass


@dataclass(frozen=True)
class Reference:
    """A measurable object named in the problem: an angle or a segment length."""
    kind: str  # "angle" or "segment"
    name: str


@dataclass(frozen=True)
class Quantity:
    value: float
    unit: str | None  # canonical unit id, for example "cm" or "deg"


@dataclass(frozen=True)
class Equation:
    """Sum of terms = sum of terms. Terms are References or Quantities."""
    lhs: tuple
    rhs: tuple
