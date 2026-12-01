"""Елементи задачі та величини, які на них можна виміряти.

Елемент описує один об'єкт умови так, як його назвав текст: вид (сторона, кут, висота…),
назву, якщо вона є (`AB`, `B`), роль (катет, основа, кут при вершині…) і уточнення
(менший, третій…). Що саме означають види, ролі й уточнення — визначено в онтології, а не тут.

`Pointer` — це займенник («ця сторона», «вони»), який остаточно розкриває зв'язувач.
`Magnitude` — те, що можна виміряти: довжина сторони, градусна міра кута, площа трикутника.
"""

from dataclasses import dataclass

MAIN_TRIANGLE = "T"  # ідентифікатор трикутника, про який ідеться в задачі


@dataclass(frozen=True)
class Element:
    """Один об'єкт задачі: вид, назва, роль і уточнення."""

    id: str
    kind: str  # triangle, side, angle, altitude, median, bisector, point, incircle...
    name: str | None = None  # AB, B, BAC; відсутня для «катети», «третя сторона»
    role: str | None = None  # leg, hypotenuse, base, lateral, exterior...
    selector: str | None = None  # smaller, smallest, third, unknown...
    triangle: str = MAIN_TRIANGLE


@dataclass(frozen=True)
class Pointer:
    """«Ця сторона», «вони»: останні `count` елементів цього виду, згадані раніше.

    Зв'язувач замінює вказівник на конкретні елементи."""

    kind: str
    count: int = 1


@dataclass(frozen=True)
class Magnitude:
    """Те, що можна виміряти: довжина сторони, міра кута, площа трикутника."""

    element: str
    measure: str  # length, degrees, perimeter, area, radius, diameter

    def remap(self, mapping: dict) -> "Magnitude":
        """Той самий вимір, але для елемента, на який його перенаправили."""
        return Magnitude(mapping.get(self.element, self.element), self.measure)
