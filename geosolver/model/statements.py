"""Твердження задачі та сама задача.

`Problem` — те, з чим працює розв'язувач: елементи, твердження про них і запит. Кожне
твердження вміє переписати ідентифікатори елементів, які згадує: `remap({"e4": "e1"})`
означає «e4 — це той самий об'єкт, що e1». Це дозволяє зв'язувачу зливати елементи,
не переписуючи кожне твердження окремо.
"""

from dataclasses import dataclass, replace

from geosolver.errors import BindingError
from geosolver.model.elements import MAIN_TRIANGLE, Element, Magnitude
from geosolver.model.facts import Equation, Quantity


@dataclass(frozen=True)
class TriangleClass:
    """Трикутник належить до класу: рівнобедрений, прямокутний… Назви класів беруться з онтології."""

    concept: str
    triangle: str = MAIN_TRIANGLE

    def remap(self, mapping: dict) -> "TriangleClass":
        return replace(self, triangle=mapping.get(self.triangle, self.triangle))


@dataclass(frozen=True)
class ValueFact:
    """Величина відома: «катет дорівнює 6 см»."""

    magnitude: Magnitude
    quantity: Quantity

    def remap(self, mapping: dict) -> "ValueFact":
        return replace(self, magnitude=self.magnitude.remap(mapping))


@dataclass(frozen=True)
class EquationFact:
    """Формальний запис на зразок `AB = BC`. До зв'язування посилається на назви (`Reference`),
    після зв'язування — на виміри елементів (`Magnitude`)."""

    equation: Equation

    def remap(self, mapping: dict) -> "EquationFact":
        # запис зводиться до імен, тому перейменування елементів його не стосується
        return self


@dataclass(frozen=True)
class GroupRatio:
    """Елементи співвідносяться як частини: сторони 2 : 3 : 4."""

    elements: tuple
    parts: tuple

    def remap(self, mapping: dict) -> "GroupRatio":
        return replace(self, elements=tuple(mapping.get(item, item) for item in self.elements))


@dataclass(frozen=True)
class Relation:
    """Зв'язок між елементами: медіана проведена до сторони, кут лежить між двома сторонами.
    Об'єктом може бути `Pointer`, поки задачу не зв'язано."""

    kind: str
    subject: str
    objects: tuple

    def remap(self, mapping: dict) -> "Relation":
        objects = tuple(mapping.get(item, item) if isinstance(item, str) else item for item in self.objects)
        return replace(self, subject=mapping.get(self.subject, self.subject), objects=objects)


@dataclass(frozen=True)
class Construction:
    """Трикутник, побудований з іншого: трикутник, сторонами якого є середні лінії даного."""

    triangle: str
    source: str
    kind: str

    def remap(self, mapping: dict) -> "Construction":
        return replace(self, triangle=mapping.get(self.triangle, self.triangle),
                       source=mapping.get(self.source, self.source))


@dataclass(frozen=True)
class Query:
    """Що потрібно знайти."""

    magnitude: Magnitude

    def remap(self, mapping: dict) -> "Query":
        return Query(self.magnitude.remap(mapping))


@dataclass(frozen=True)
class Problem:
    """Задача, з якою може працювати розв'язувач: елементи, твердження про них і запит.
    Порядок елементів — це порядок згадування в тексті."""

    elements: tuple
    facts: tuple
    query: Query

    def __post_init__(self):
        # ідентифікатори мусять бути унікальні, інакше твердження посилалися б у нікуди
        ids = [element.id for element in self.elements]
        if len(set(ids)) != len(ids):
            raise BindingError(f"Element ids are not unique: {sorted(item for item in ids if ids.count(item) > 1)}")

    def element(self, element_id: str) -> Element:
        """Елемент за ідентифікатором."""
        for element in self.elements:
            if element.id == element_id:
                return element
        raise BindingError(f"Unknown element {element_id!r}")

    def position(self, element_id: str) -> int:
        """Позиція елемента в порядку згадування."""
        return self.elements.index(self.element(element_id))

    def facts_of(self, fact_type: type) -> tuple:
        """Усі твердження певного виду."""
        return tuple(fact for fact in self.facts if isinstance(fact, fact_type))

    def remapped(self, mapping: dict) -> "Problem":
        """Прибирає елементи, перелічені в mapping, і перенаправляє всі твердження на їхні замінники."""
        elements = tuple(item for item in self.elements if item.id not in mapping)
        facts = tuple(fact.remap(mapping) for fact in self.facts)
        return replace(self, elements=elements, facts=facts, query=self.query.remap(mapping))

    def with_added(self, elements: tuple = (), facts: tuple = ()) -> "Problem":
        """Той самий опис плюс нові елементи й твердження; наявні твердження не дублюються."""
        new_facts = tuple(fact for fact in facts if fact not in self.facts)
        return replace(self, elements=self.elements + tuple(elements), facts=self.facts + new_facts)
