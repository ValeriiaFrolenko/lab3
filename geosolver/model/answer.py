"""Відповідь на задачу.

`Answer` — кінцевий результат конвеєра: значення шуканої величини, її одиниця й те, що саме
вимірювали. Одиниця дорівнює `None`, лише якщо величина безрозмірна.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Answer:
    """Значення шуканої величини та її одиниця."""

    element: str  # ідентифікатор елемента, який вимірювали
    measure: str  # що саме вимірювали: length, degrees, perimeter, area, radius, diameter
    value: float
    unit: str | None  # ідентифікатор одиниці: cm, cm2, deg
