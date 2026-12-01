"""Стан задачі, який передається між кроками конвеєра.

`ProblemState` незмінний: кожен крок не редагує його, а повертає новий. Це дозволяє конвеєру
перевіряти, що крок змінив лише ті поля, які він оголосив у `provides`, і нічого не зіпсував
непомітно.
"""

from dataclasses import dataclass, field, fields, replace
from types import MappingProxyType

from geosolver.model.answer import Answer
from geosolver.model.entities import EntityTable
from geosolver.model.statements import Problem


@dataclass(frozen=True)
class ProblemState:
    """Усе, що конвеєр знає про одну задачу. Кроки читають його й повертають новий стан."""

    raw_text: str  # текст так, як його дав користувач, не змінюється ніколи
    text: str  # текст після препроцесингу й після вилучення формальних записів
    entities: EntityTable | None = None  # плейсхолдери назв точок, відрізків і кутів
    equations: dict = field(default_factory=dict)  # маркер запису -> кортеж Equation, лише читання
    conllu: str | None = None  # розмітка UDPipe у форматі CoNLL-U
    problem: Problem | None = None  # елементи, факти та запит
    answer: Answer | None = None  # знайдене значення й одиниця

    INITIAL_FIELDS = frozenset({"raw_text", "text"})

    def __post_init__(self):
        # словник рівнянь робимо незмінним, щоб жоден крок не міг його випадково переписати
        object.__setattr__(self, "equations", MappingProxyType(dict(self.equations)))

    @classmethod
    def start(cls, raw_text: str) -> "ProblemState":
        """Початковий стан: сирий текст, який ще не бачив жодного кроку."""
        return cls(raw_text=raw_text, text=raw_text)

    @classmethod
    def field_names(cls) -> frozenset:
        """Назви всіх полів стану — потрібні для перевірки контракту кроків."""
        return frozenset(item.name for item in fields(cls))

    def with_values(self, **values) -> "ProblemState":
        """Новий стан із заміненими полями; попередній лишається недоторканим."""
        return replace(self, **values)

    def changed_fields(self, other: "ProblemState") -> frozenset:
        """Поля, які відрізняються від іншого стану, — щоб конвеєр бачив незадекларовані зміни."""
        return frozenset(
            item.name for item in fields(self) if getattr(self, item.name) != getattr(other, item.name)
        )
