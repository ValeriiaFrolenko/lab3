from dataclasses import dataclass
@dataclass(frozen=True)
class Answer:
    """The value of the queried magnitude and its unit; None for a quantity without a unit."""
    element: str
    measure: str
    value: float
    unit: str | None
